"""
Claude by Excel Service - Delega análisis de archivos Excel a Claude by Excel via API/MCP.
Cuando el archivo es .xlsx/.xls, lo envía a Claude by Excel para análisis avanzado.
Fallback a procesamiento local con openpyxl si el servicio no está disponible.
"""
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False

try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class ClaudeExcelService:
    """Servicio para analizar archivos Excel usando Claude by Excel API/MCP."""

    def __init__(self):
        from app.core.config import get_settings
        settings = get_settings()
        self.api_url = settings.claude_excel_api_url
        self.api_key = settings.claude_excel_api_key
        self._available = bool(self.api_url and self.api_key and HTTPX_AVAILABLE)

    @property
    def is_available(self) -> bool:
        return self._available

    def analyze_pos_excel(self, file_path: str, analysis_type: str = "pos") -> Dict[str, Any]:
        """
        Analiza un archivo Excel POS usando Claude by Excel.
        Fallback a procesamiento local si no está disponible.
        """
        if self._available:
            return self._analyze_via_api(file_path, analysis_type)
        return self._analyze_local(file_path, analysis_type)

    def _analyze_via_api(self, file_path: str, analysis_type: str) -> Dict[str, Any]:
        """Envía el archivo a Claude by Excel API para análisis."""
        prompt = self._get_analysis_prompt(analysis_type)

        try:
            with open(file_path, "rb") as f:
                files = {"file": (Path(file_path).name, f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
                data = {"prompt": prompt, "output_format": "json"}
                headers = {"Authorization": f"Bearer {self.api_key}"}

                response = httpx.post(
                    self.api_url,
                    files=files,
                    data=data,
                    headers=headers,
                    timeout=120,
                )

            if response.status_code == 200:
                result = response.json()
                logger.info("Claude by Excel analysis completed successfully")
                return {
                    "source": "claude_excel",
                    "success": True,
                    "data": result,
                }
            else:
                logger.warning(f"Claude by Excel API returned {response.status_code}, falling back to local")
                return self._analyze_local(file_path, analysis_type)

        except Exception as e:
            logger.error(f"Claude by Excel API error: {e}, falling back to local")
            return self._analyze_local(file_path, analysis_type)

    def _analyze_local(self, file_path: str, analysis_type: str) -> Dict[str, Any]:
        """Análisis local con openpyxl como fallback."""
        if not OPENPYXL_AVAILABLE:
            return {"source": "local", "success": False, "error": "openpyxl not installed"}

        try:
            wb = openpyxl.load_workbook(file_path, data_only=True)
            ws = wb.active

            headers = []
            rows = []
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                if i == 0:
                    headers = [str(c).strip().lower().replace(" ", "_") if c else f"col_{j}" for j, c in enumerate(row)]
                else:
                    row_dict = {}
                    for j, val in enumerate(row):
                        if j < len(headers):
                            row_dict[headers[j]] = val
                    if any(v is not None for v in row_dict.values()):
                        rows.append(row_dict)

            wb.close()

            result = {
                "source": "local_openpyxl",
                "success": True,
                "data": {
                    "headers": headers,
                    "row_count": len(rows),
                    "rows": rows,
                    "sheet_name": ws.title,
                },
            }

            if analysis_type == "pos":
                result["data"]["analysis"] = self._local_pos_analysis(rows, headers)

            return result

        except Exception as e:
            logger.error(f"Local Excel analysis failed: {e}")
            return {"source": "local", "success": False, "error": str(e)}

    def _local_pos_analysis(self, rows: List[Dict], headers: List[str]) -> Dict:
        """Análisis POS básico local."""
        from collections import Counter

        product_col = next((h for h in headers if h in ("producto", "product", "item", "nombre", "descripcion")), None)
        qty_col = next((h for h in headers if h in ("cantidad", "quantity", "qty", "unidades")), None)
        total_col = next((h for h in headers if h in ("total", "monto", "amount", "importe", "subtotal")), None)
        hour_col = next((h for h in headers if h in ("hora", "hour", "time", "fecha_hora")), None)

        product_sales = Counter()
        product_revenue = Counter()
        hour_sales = Counter()

        for row in rows:
            product = str(row.get(product_col, "")).strip() if product_col else ""
            qty = self._safe_float(row.get(qty_col)) if qty_col else 1.0
            total = self._safe_float(row.get(total_col)) if total_col else 0.0
            hour = row.get(hour_col) if hour_col else None

            if product:
                product_sales[product] += qty
                product_revenue[product] += total

            if hour:
                try:
                    h = int(str(hour).split(":")[0].split(" ")[-1])
                    hour_sales[h] += 1
                except (ValueError, IndexError):
                    pass

        # Clasificación ABC
        abc = self._abc_classification(product_revenue)

        return {
            "total_products": len(product_sales),
            "total_revenue": sum(product_revenue.values()),
            "top_10": product_sales.most_common(10),
            "bottom_10": product_sales.most_common()[-10:] if len(product_sales) > 10 else [],
            "peak_hours": hour_sales.most_common(5),
            "abc_classification": abc,
        }

    def _abc_classification(self, product_revenue: Dict) -> Dict[str, List]:
        """Clasificación ABC de productos por revenue."""
        if not product_revenue:
            return {"A": [], "B": [], "C": []}

        sorted_products = sorted(product_revenue.items(), key=lambda x: x[1], reverse=True)
        total = sum(v for _, v in sorted_products)
        if total == 0:
            return {"A": [], "B": [], "C": []}

        cumulative = 0
        result = {"A": [], "B": [], "C": []}
        for product, revenue in sorted_products:
            cumulative += revenue
            pct = cumulative / total
            if pct <= 0.80:
                result["A"].append({"product": product, "revenue": revenue})
            elif pct <= 0.95:
                result["B"].append({"product": product, "revenue": revenue})
            else:
                result["C"].append({"product": product, "revenue": revenue})

        return result

    def _safe_float(self, val) -> float:
        if val is None:
            return 0.0
        try:
            return float(str(val).replace("$", "").replace(".", "").replace(",", "."))
        except (ValueError, TypeError):
            return 0.0

    def _get_analysis_prompt(self, analysis_type: str) -> str:
        """Prompt especializado para Claude by Excel según tipo de análisis."""
        prompts = {
            "pos": """Analiza este archivo Excel de ventas/inventario POS y devuelve un JSON con:
1. "top_products": lista de los 10 productos más vendidos con cantidad y revenue
2. "slow_products": lista de los 10 productos menos vendidos
3. "dead_products": productos sin ventas en los últimos 30 días
4. "peak_hours": horas pico de ventas (top 5) con cantidad de transacciones
5. "abc_classification": clasificación ABC (A=80% revenue, B=15%, C=5%)
6. "inventory_rotation": días promedio de rotación por producto
7. "sales_trend": tendencia de ventas por producto (subiendo/bajando/estable)
8. "daily_pattern": patrón de ventas por día de la semana
9. "total_revenue": revenue total
10. "total_transactions": total de transacciones
Responde SOLO con el JSON, sin texto adicional.""",
            "inventory": """Analiza este archivo Excel de inventario y devuelve un JSON con:
1. "stock_levels": niveles de stock por producto
2. "below_minimum": productos por debajo del stock mínimo
3. "overstock": productos con exceso de stock
4. "rotation_days": días de rotación promedio
5. "dead_stock": productos sin movimiento >30 días
Responde SOLO con el JSON.""",
        }
        return prompts.get(analysis_type, prompts["pos"])
