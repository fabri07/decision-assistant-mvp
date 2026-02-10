from typing import Dict


def build_agent_message(decision_payload: Dict) -> str:
    if decision_payload.get("missing_data"):
        return decision_payload["agent_message"]

    option_1 = decision_payload.get("option_1")
    option_2 = decision_payload.get("option_2")
    do_not_do = decision_payload.get("do_not_do")

    base_message = (
        f"Tipo {decision_payload['decision_type']}: {decision_payload['diagnosis']} "
        f"Regla: {decision_payload['rule']} "
        f"Riesgo: {decision_payload['risk_if_no_action']} "
        f"Beneficio: {decision_payload['expected_benefit']} "
    )

    if option_1 or option_2:
        opt1_action = option_1.get("action") if option_1 else "Sin opción 1"
        opt2_action = option_2.get("action") if option_2 else "Sin opción 2"
        dont_action = do_not_do.get("action") if do_not_do else "No improvisar"
        return f"{base_message}Opción 1: {opt1_action} Opción 2: {opt2_action} Qué no hacer: {dont_action}"

    return f"{base_message}No hay opciones. Necesito ordenar información primero."