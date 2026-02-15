"""
POS Export Processor - Análisis avanzado de CSVs de ventas/inventario.
Detecta productos top/muertos, horas pico, clasificación ABC, rotación,
tendencias de ventas. Delega Excel a Claude by Excel cuando está disponible.
"""
from datetime import date, timedelta
from typing import Dict, Any, List
from collections import Counter, defaultdict
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor
from app.models import Product


class PosExportProcessor(AutomationProcessor):
    name = "pos_export"

    def classify(self, db, business_id, payload) -> str:
        data = payload.get("data", payload)

        # Si viene de Claude by Excel, ya está analizado
        if data.get("source") == "claude_excel":
            return "claude_excel_analyzed"

        text = str(data).lower()
        if any(w in text for w in ["stock", "inventario", "existencia"]):
            return "stock"
        return "ventas"

    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)

        # Si Claude by Excel ya lo analizó, usar esos datos
        if doc_type == "claude_excel_analyzed":
            return {
                "doc_type": doc_type,
                "claude_analysis": data.get("data", {}),
                "rows": data.get("data", {}).get("rows", []),
                "row_count": data.get("data", {}).get("row_count", 0),
            }

        rows = data.get("rows", [])
        return {
            "doc_type": doc_type,
            "row_count": len(rows),
            "rows": rows,
        }

    def analyze(self, db, business_id, extracted) -> Dict:
        # Si Claude by Excel ya proveyó análisis, enriquecerlo con datos de DB
        if extracted.get("claude_analysis"):
            analysis = extracted["claude_analysis"].get("analysis", extracted["claude_analysis"])
            analysis["source"] = "claude_excel"
            # Enriquecer con dead products de DB
            analysis["dead_products"] = self._find_dead_products(
                db, business_id, set(
                    p.get("product", "") for p in analysis.get("top_products", [])
                )
            )
            return analysis

        rows = extracted.get("rows", [])
        return self._analyze_rows(db, business_id, rows)

    def _analyze_rows(self, db, business_id, rows: List[Dict]) -> Dict:
        """Análisis completo de filas de datos POS."""
        product_sales = Counter()
        product_revenue = Counter()
        product_qty_by_date = defaultdict(lambda: Counter())
        hour_sales = Counter()
        day_of_week_sales = Counter()
        hour_by_day = defaultdict(Counter)

        for row in rows:
            product = self._get_field(row, ["producto", "product", "item", "nombre", "descripcion"])
            qty = self._safe_float(self._get_field(row, ["cantidad", "quantity", "qty", "unidades"]), 1)
            total = self._safe_float(self._get_field(row, ["total", "monto", "amount", "importe", "subtotal"]))
            hora = self._get_field(row, ["hora", "hour", "time"])
            fecha = self._get_field(row, ["fecha", "date", "dia"])

            if product:
                product_sales[product] += qty
                product_revenue[product] += total

                if fecha:
                    product_qty_by_date[product][str(fecha)] += qty

            if hora:
                try:
                    h = int(str(hora).split(":")[0].split(" ")[-1])
                    hour_sales[h] += 1
                    if fecha:
                        day_of_week_sales[self._get_day_name(fecha)] += 1
                        hour_by_day[self._get_day_name(fecha)][h] += 1
                except (ValueError, IndexError):
                    pass

        # Top y bottom productos
        top_products = [{"product": p, "qty": q, "revenue": product_revenue.get(p, 0)}
                        for p, q in product_sales.most_common(10)]
        slow_products = [{"product": p, "qty": q, "revenue": product_revenue.get(p, 0)}
                         for p, q in product_sales.most_common()[-10:]] if len(product_sales) > 10 else []

        # Horas pico (top 5)
        peak_hours = [{"hour": h, "sales": s} for h, s in hour_sales.most_common(5)]

        # Horas pico por día de semana
        peak_by_day = {}
        for day, hours in hour_by_day.items():
            top_hour = hours.most_common(1)
            if top_hour:
                peak_by_day[day] = {"hour": top_hour[0][0], "sales": top_hour[0][1]}

        # Clasificación ABC
        abc = self._abc_classification(product_revenue)

        # Productos muertos (en DB con stock pero sin ventas)
        sold_names = set(product_sales.keys())
        dead_products = self._find_dead_products(db, business_id, sold_names)

        # Tendencia de ventas por producto
        trends = self._calculate_trends(product_qty_by_date)

        # Rotación de inventario
        rotation = self._calculate_rotation(db, business_id, product_sales, len(rows))

        return {
            "total_rows": len(rows),
            "unique_products": len(product_sales),
            "top_products": top_products,
            "slow_products": slow_products,
            "dead_products": dead_products[:5],
            "peak_hours": peak_hours,
            "peak_by_day": peak_by_day,
            "day_distribution": dict(day_of_week_sales.most_common()),
            "total_revenue": sum(product_revenue.values()),
            "abc_classification": abc,
            "trends": trends,
            "rotation": rotation,
            "source": "local",
        }

    def _find_dead_products(self, db, business_id, sold_names: set) -> List[Dict]:
        """Encuentra productos con stock pero sin ventas."""
        db_products = db.query(Product).filter(
            Product.business_id == business_id,
            Product.active == True,
        ).all()

        dead = []
        thirty_days_ago = date.today() - timedelta(days=30)

        for p in db_products:
            is_dead = False
            if p.name not in sold_names and p.stock_now and p.stock_now > 0:
                is_dead = True
            elif p.last_sale and p.last_sale < thirty_days_ago and p.stock_now and p.stock_now > 0:
                is_dead = True

            if is_dead:
                days_without_sale = (date.today() - p.last_sale).days if p.last_sale else None
                dead.append({
                    "name": p.name,
                    "stock": p.stock_now,
                    "last_sale": p.last_sale.isoformat() if p.last_sale else None,
                    "days_without_sale": days_without_sale,
                    "capital_locked": float(p.unit_cost * p.stock_now) if p.unit_cost and p.stock_now else None,
                })

        dead.sort(key=lambda x: x.get("days_without_sale") or 999, reverse=True)
        return dead

    def _abc_classification(self, product_revenue: Counter) -> Dict:
        """Clasificación ABC: A=80% revenue, B=15%, C=5%."""
        if not product_revenue:
            return {"A": [], "B": [], "C": [], "summary": {}}

        sorted_products = product_revenue.most_common()
        total = sum(v for _, v in sorted_products)
        if total == 0:
            return {"A": [], "B": [], "C": [], "summary": {}}

        cumulative = 0
        result = {"A": [], "B": [], "C": []}
        for product, revenue in sorted_products:
            cumulative += revenue
            pct = cumulative / total
            category = "A" if pct <= 0.80 else ("B" if pct <= 0.95 else "C")
            result[category].append({"product": product, "revenue": revenue})

        result["summary"] = {
            "A_count": len(result["A"]),
            "B_count": len(result["B"]),
            "C_count": len(result["C"]),
            "A_pct_products": round(len(result["A"]) / len(sorted_products) * 100, 1) if sorted_products else 0,
        }
        return result

    def _calculate_trends(self, product_qty_by_date: dict) -> Dict[str, str]:
        """Calcula tendencia de ventas por producto (subiendo/bajando/estable)."""
        trends = {}
        for product, date_sales in product_qty_by_date.items():
            if len(date_sales) < 2:
                trends[product] = "sin_datos"
                continue

            sorted_dates = sorted(date_sales.items())
            mid = len(sorted_dates) // 2
            first_half = sum(v for _, v in sorted_dates[:mid]) if mid > 0 else 0
            second_half = sum(v for _, v in sorted_dates[mid:])

            if first_half == 0:
                trends[product] = "subiendo" if second_half > 0 else "estable"
            else:
                change = (second_half - first_half) / first_half
                if change > 0.1:
                    trends[product] = "subiendo"
                elif change < -0.1:
                    trends[product] = "bajando"
                else:
                    trends[product] = "estable"

        return trends

    def _calculate_rotation(self, db, business_id, product_sales: Counter, total_rows: int) -> List[Dict]:
        """Calcula días de rotación de inventario por producto."""
        db_products = db.query(Product).filter(
            Product.business_id == business_id,
            Product.active == True,
        ).all()

        rotation = []
        for p in db_products:
            daily_avg = product_sales.get(p.name, 0)
            if daily_avg > 0 and p.stock_now and p.stock_now > 0:
                # Estimar días que dura el stock actual
                days_of_data = max(total_rows / max(len(product_sales), 1), 1)
                avg_daily = daily_avg / days_of_data
                days_of_stock = p.stock_now / avg_daily if avg_daily > 0 else 999
                rotation.append({
                    "product": p.name,
                    "stock": p.stock_now,
                    "avg_daily_sales": round(avg_daily, 2),
                    "days_of_stock": round(days_of_stock, 1),
                    "needs_reorder": days_of_stock < 7,
                })

        rotation.sort(key=lambda x: x["days_of_stock"])
        return rotation[:10]

    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []

        # A53 - Productos lentos/muertos
        dead = analysis.get("dead_products", [])
        if dead:
            names = ", ".join(d["name"][:15] for d in dead[:3])
            capital = sum(d.get("capital_locked", 0) or 0 for d in dead)
            capital_text = f" Capital inmovilizado: ${capital:,.0f}." if capital > 0 else ""
            decisions.append({
                "code": "A53_DETECT_SLOW_PRODUCTS",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": f"{len(dead)} productos sin venta con stock",
                "diagnosis": f"Productos sin movimiento: {names}.{capital_text} Ocupan capital y espacio.",
            })

        # A56 - Clasificación ABC
        abc = analysis.get("abc_classification", {})
        summary = abc.get("summary", {})
        if summary.get("A_count"):
            a_pct = summary.get("A_pct_products", 0)
            decisions.append({
                "code": "A56_ABC_CLASSIFICATION",
                "type": "A",
                "priority": 3,
                "impact": "normal",
                "rule": f"Clasificación ABC: {summary['A_count']} productos generan 80% del ingreso",
                "diagnosis": (
                    f"Solo el {a_pct}% de tus productos ({summary['A_count']}) genera el 80% de los ingresos. "
                    f"Tenés {summary.get('C_count', 0)} productos categoría C (5% del ingreso) que podrían optimizarse."
                ),
            })

        # B59 - Stockear más de los rápidos
        top = analysis.get("top_products", [])
        if top:
            top_item = top[0]
            top_name = top_item.get("product", top_item) if isinstance(top_item, dict) else top_item
            decisions.append({
                "code": "B59_INCREASE_STOCK_FAST",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": f"Producto top: {top_name}",
                "diagnosis": f"{top_name} es tu producto más vendido. Asegurar stock.",
                "risk": "Quedarse sin stock del más vendido",
                "benefit": "Maximizar ventas del producto estrella",
                "option_1": {
                    "title": f"Aumentar stock de {str(top_name)[:20]}",
                    "action": "Comprar 20% más en próximo pedido",
                    "output": "Menos quiebres de stock",
                },
                "option_2": {
                    "title": "Mantener nivel actual",
                    "action": "Seguir con mismo pedido",
                    "output": "Riesgo de faltante",
                },
            })

        # B60 - Sacar no rentables
        slow = analysis.get("slow_products", [])
        if slow and dead:
            decisions.append({
                "code": "B60_REMOVE_UNPROFITABLE",
                "type": "B",
                "priority": 4,
                "impact": "normal",
                "rule": f"{len(dead)} productos muertos detectados",
                "diagnosis": "Hay productos que ocupan espacio sin generar ventas",
                "risk": "Capital inmovilizado en productos que no rotan",
                "benefit": "Liberar capital y espacio para productos rentables",
                "option_1": {
                    "title": "Liquidar productos muertos",
                    "action": "Oferta del 30-50% para mover stock",
                    "output": "Recuperar parte del capital",
                },
                "option_2": {
                    "title": "Dejar de reponer",
                    "action": "No comprar más, vender lo que queda a precio normal",
                    "output": "Salida gradual",
                },
            })

        # B61 - Personal en horas pico
        peak = analysis.get("peak_hours", [])
        if len(peak) >= 2:
            hours_text = ", ".join(f"{p['hour']}hs" for p in peak[:3])
            decisions.append({
                "code": "B61_PEAK_HOUR_STAFFING",
                "type": "B",
                "priority": 3,
                "impact": "normal",
                "rule": f"Horas pico detectadas: {hours_text}",
                "diagnosis": f"Las horas con más ventas son {hours_text}. Optimizar personal.",
                "risk": "Perder ventas por falta de atención en horas clave",
                "benefit": "Mayor conversión en momentos de alta demanda",
                "option_1": {
                    "title": "Reforzar personal en horas pico",
                    "action": f"Agregar personal entre las {peak[0]['hour']}hs y las {peak[0]['hour'] + 2}hs",
                    "output": "Mejor atención = más ventas",
                },
                "option_2": {
                    "title": "Reorganizar turnos actuales",
                    "action": "Mover horarios para cubrir picos sin costo extra",
                    "output": "Sin costo adicional",
                },
            })

        # B62 - Liquidación de stock muerto
        if dead and len(dead) >= 3:
            total_capital = sum(d.get("capital_locked", 0) or 0 for d in dead)
            if total_capital > 0:
                decisions.append({
                    "code": "B62_DEAD_STOCK_LIQUIDATION",
                    "type": "B",
                    "priority": 2,
                    "impact": "alto",
                    "rule": f"${total_capital:,.0f} en stock muerto",
                    "diagnosis": f"Tenés ${total_capital:,.0f} inmovilizados en {len(dead)} productos sin rotación.",
                    "risk": "Capital parado que podría estar generando ventas",
                    "benefit": f"Recuperar hasta ${total_capital:,.0f} para reinvertir",
                    "option_1": {
                        "title": "Liquidación agresiva",
                        "action": "Oferta del 50% en productos muertos por 2 semanas",
                        "output": f"Recuperar ~${total_capital * 0.5:,.0f}",
                    },
                    "option_2": {
                        "title": "Plan gradual",
                        "action": "Descuento progresivo: 20% semana 1, 30% semana 2, 50% semana 3",
                        "output": "Mejor recuperación de capital",
                    },
                })

        # Reorder urgente por rotación
        rotation = analysis.get("rotation", [])
        urgent_reorder = [r for r in rotation if r.get("needs_reorder")]
        if urgent_reorder:
            names = ", ".join(r["product"][:15] for r in urgent_reorder[:3])
            decisions.append({
                "code": "A57_URGENT_REORDER",
                "type": "A",
                "priority": 2,
                "impact": "alto",
                "rule": f"{len(urgent_reorder)} productos con <7 días de stock",
                "diagnosis": f"Productos próximos a agotarse: {names}. Reponer urgente.",
            })

        return decisions

    # =========================================================================
    # Helpers
    # =========================================================================

    def _get_field(self, row: Dict, keys: List[str]) -> Any:
        for k in keys:
            val = row.get(k)
            if val is not None:
                return val
        return None

    def _safe_float(self, val, default: float = 0.0) -> float:
        if val is None:
            return default
        try:
            return float(str(val).replace("$", "").replace(".", "").replace(",", "."))
        except (ValueError, TypeError):
            return default

    def _get_day_name(self, fecha) -> str:
        day_names = {0: "lunes", 1: "martes", 2: "miercoles", 3: "jueves",
                     4: "viernes", 5: "sabado", 6: "domingo"}
        try:
            if hasattr(fecha, "weekday"):
                return day_names[fecha.weekday()]
            from datetime import datetime
            for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
                try:
                    d = datetime.strptime(str(fecha), fmt)
                    return day_names[d.weekday()]
                except ValueError:
                    continue
        except Exception:
            pass
        return "desconocido"

    def process_excel(self, db, business_id, file_path: str) -> Dict:
        """Procesa un archivo Excel POS via Claude by Excel o local."""
        from app.services.claude_excel_service import ClaudeExcelService
        excel_service = ClaudeExcelService()
        result = excel_service.analyze_pos_excel(file_path)

        if result.get("success"):
            payload = {"data": result}
            return self.process(db, business_id, payload)

        return {
            "processor": self.name,
            "success": False,
            "error": result.get("error", "Excel analysis failed"),
        }
