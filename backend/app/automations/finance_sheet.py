"""
Finance Sheet Processor - Excel/Google Sheets de finanzas.
Valida, consolida, calcula KPIs, detecta anomalías.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.automations.base import AutomationProcessor
from app.models import WeeklyMetric


class FinanceSheetProcessor(AutomationProcessor):
    name = "finance_sheet"
    
    def classify(self, db, business_id, payload) -> str:
        data = payload.get("data", payload)
        text = str(data).lower()
        
        if any(w in text for w in ["ingreso", "egreso", "flujo", "caja"]):
            return "cashflow"
        if any(w in text for w in ["balance", "activo", "pasivo"]):
            return "balance"
        if any(w in text for w in ["gasto", "expense", "costo"]):
            return "expenses"
        return "general"
    
    def extract(self, db, business_id, payload, doc_type) -> Dict:
        data = payload.get("data", payload)
        rows = data.get("rows", [])
        
        totals = {"ingresos": 0, "egresos": 0, "errors": []}
        
        for row in rows:
            monto = row.get("monto") or row.get("amount") or row.get("total")
            if monto:
                try:
                    val = float(str(monto).replace("$", "").replace(".", "").replace(",", "."))
                    if val < 0:
                        totals["errors"].append(f"Monto negativo: {val}")
                    if val > 10_000_000:
                        totals["errors"].append(f"Monto anómalo: {val}")
                    
                    tipo = str(row.get("tipo") or row.get("type") or "").lower()
                    if any(w in tipo for w in ["ingreso", "venta", "income"]):
                        totals["ingresos"] += val
                    else:
                        totals["egresos"] += val
                except ValueError:
                    totals["errors"].append(f"Monto no numérico: {monto}")
        
        return {
            "doc_type": doc_type,
            "row_count": len(rows),
            "totals": totals,
            "raw_rows": rows[:50],
        }
    
    def analyze(self, db, business_id, extracted) -> Dict:
        totals = extracted.get("totals", {})
        ingresos = totals.get("ingresos", 0)
        egresos = totals.get("egresos", 0)
        errors = totals.get("errors", [])
        
        analysis = {
            "ingresos": ingresos,
            "egresos": egresos,
            "data_errors": errors,
            "kpis": {},
            "patterns": [],
        }
        
        # KPIs
        if ingresos > 0:
            analysis["kpis"]["margen_bruto_pct"] = round(((ingresos - egresos) / ingresos) * 100, 1)
        
        flujo = ingresos - egresos
        analysis["kpis"]["flujo_neto"] = flujo
        
        # Punto de equilibrio estimado
        if egresos > 0:
            # Asumir 26 días/mes
            daily_cost = egresos / 26
            analysis["kpis"]["costo_diario"] = round(daily_cost, 0)
            analysis["kpis"]["punto_equilibrio_diario"] = round(daily_cost, 0)
        
        # Comparar con histórico
        metrics = db.query(WeeklyMetric).filter(
            WeeklyMetric.business_id == business_id
        ).order_by(WeeklyMetric.week_start.desc()).limit(4).all()
        
        if metrics:
            avg_sales = sum(float(m.sales_total or 0) for m in metrics) / len(metrics)
            avg_expenses = sum(float(m.expenses_total or 0) for m in metrics) / len(metrics)
            
            if avg_sales > 0 and ingresos > 0:
                vs_avg = ((ingresos - avg_sales) / avg_sales) * 100
                analysis["kpis"]["vs_avg_sales_pct"] = round(vs_avg, 1)
            
            if avg_expenses > 0 and egresos > 0:
                vs_avg_exp = ((egresos - avg_expenses) / avg_expenses) * 100
                analysis["kpis"]["vs_avg_expenses_pct"] = round(vs_avg_exp, 1)
        
        # Patrones
        if flujo < 0:
            analysis["patterns"].append("negative_cashflow")
        
        if len(errors) > 3:
            analysis["patterns"].append("data_quality_issue")
        
        return analysis
    
    def decide(self, db, business_id, analysis) -> List[Dict]:
        decisions = []
        kpis = analysis.get("kpis", {})
        patterns = analysis.get("patterns", [])
        
        # A52 - Caja mínima real
        if "costo_diario" in kpis:
            cash_min = kpis["costo_diario"] * 7  # 1 semana
            decisions.append({
                "code": "A52_CALC_REAL_CASH_MIN",
                "type": "A",
                "priority": 1,
                "impact": "alto",
                "rule": f"Caja mínima calculada: ${cash_min:,.0f}",
                "diagnosis": f"Tu costo diario es ${kpis['costo_diario']:,.0f}. Necesitás al menos ${cash_min:,.0f} de reserva (7 días).",
            })
        
        # B58 - Modo defensivo
        if "negative_cashflow" in patterns:
            decisions.append({
                "code": "B58_ACTIVATE_DEFENSIVE_MODE",
                "type": "B",
                "priority": 1,
                "impact": "alto",
                "rule": "Flujo de caja negativo detectado",
                "diagnosis": f"Tus egresos (${analysis['egresos']:,.0f}) superan tus ingresos (${analysis['ingresos']:,.0f})",
                "risk": "Si seguís así, vas a quedar sin caja",
                "benefit": "Frenar la pérdida y estabilizar",
                "option_1": {
                    "title": "Activar modo defensivo",
                    "action": "Congelar gastos no esenciales y revisar cada salida",
                    "output": "Reducir egresos 15-25%",
                },
                "option_2": {
                    "title": "Buscar ingreso extra",
                    "action": "Liquidar stock lento, activar promos",
                    "output": "Generar ingreso adicional rápido",
                },
            })
        
        # B56 - Limitar retiros
        if kpis.get("margen_bruto_pct", 100) < 15:
            decisions.append({
                "code": "B56_LIMIT_WITHDRAWALS",
                "type": "B",
                "priority": 1,
                "impact": "alto",
                "rule": f"Margen bruto solo {kpis['margen_bruto_pct']}%",
                "diagnosis": f"Tu margen es {kpis['margen_bruto_pct']}%, muy bajo para sostener retiros",
                "risk": "Retiros excesivos pueden dejar sin capital de trabajo",
                "benefit": "Preservar caja operativa",
                "option_1": {
                    "title": "Limitar retiros al 50%",
                    "action": "Máximo retirar 50% de la ganancia",
                    "output": "Caja se estabiliza en 2-3 semanas",
                },
                "option_2": {
                    "title": "No retirar este mes",
                    "action": "Reinvertir todo hasta estabilizar",
                    "output": "Recuperación más rápida",
                },
            })
        
        return decisions
