"""F04 (recorte descritivo): ponto de atenção investigativo a partir do snapshot liberado.

Não é detector F10, modelo treinado nem confirmação de vazamento. Compara a
pressão de cada junção no instante exibido com a média das amostras já
liberadas até esse instante (pressure_stats do mesmo snapshot). A série Net3 de
referência não contém vazamento injetado: o desvio reflete demanda e operação.

Níveis de localização (Ref 4): A = setor (Net3, setor único — DEC-016);
B = trechos candidatos adjacentes ao nó de maior queda (área de busca);
C = ponto exato na tubulação, fora do escopo do MVP.
"""

# Limiar de exibição heurístico, não calibrado: abaixo dele o banner informa
# ausência de desvio relevante em vez de apontar um nó.
DISPLAY_THRESHOLD_MCA = 1.0
MIN_RELEASED_SAMPLES = 2


def pressure_attention(snapshot: dict, layout: dict, lengths_m: dict | None = None) -> dict:
    """Retorna o estado do banner; nunca altera o snapshot recebido."""
    sample = snapshot.get("sample")
    base = {"method": "desvio_media_amostras_liberadas", "threshold_mca": DISPLAY_THRESHOLD_MCA,
            "sample_index": None if sample is None else sample["sample_index"],
            "classification": "anomalia_descritiva"}
    stats = {item["node_id"]: item for item in snapshot.get("pressure_stats") or []}
    current = {node["node_id"]: node for node in snapshot.get("nodes") or [] if node.get("node_type") == "Junction"}
    samples = max((item["samples"] for item in stats.values()), default=0)
    if sample is None or samples < MIN_RELEASED_SAMPLES:
        return {**base, "status": "indisponivel", "released_samples": samples,
                "reason": f"Exige ao menos {MIN_RELEASED_SAMPLES} amostras liberadas para comparar com a média; há {samples}."}
    deviations = []
    for node_id, node in current.items():
        stat = stats.get(node_id)
        if stat is None or node.get("pressure_mca") is None or stat.get("mean_pressure_mca") is None:
            continue
        deviations.append((node["pressure_mca"] - stat["mean_pressure_mca"], node_id, node["pressure_mca"], stat["mean_pressure_mca"]))
    if not deviations:
        return {**base, "status": "indisponivel", "released_samples": samples,
                "reason": "Sem pressões de junções no snapshot liberado."}
    deviation, node_id, pressure, mean = min(deviations)
    result = {**base, "released_samples": samples, "node_id": node_id, "deviation_mca": deviation,
              "pressure_mca": pressure, "mean_pressure_mca": mean}
    if deviation > -DISPLAY_THRESHOLD_MCA:
        return {**result, "status": "sem_desvio_relevante"}
    candidates = sorted(ident for ident, item in layout.items() if node_id in (item["start_node_id"], item["end_node_id"]))
    lengths_m = lengths_m or {}
    known = [lengths_m[ident] for ident in candidates if lengths_m.get(ident) is not None]
    search_km = sum(known) / 1000 if len(known) == len(candidates) and candidates else None
    total_km = sum(lengths_m.values()) / 1000 if lengths_m else None
    return {**result, "status": "atencao", "candidate_pipes": candidates,
            "search_km": search_km, "total_km": total_km,
            "levels": {"A": "alcancado", "B": "alcancado" if candidates else "nao_sustentado", "C": "fora_do_escopo"}}
