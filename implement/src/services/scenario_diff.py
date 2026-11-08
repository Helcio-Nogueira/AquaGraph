"""F05 (T05-04/T05-11): diferenças elemento a elemento entre referência e alternativa.

ΔP_i = P_i,alternativa − P_i,referência (mca) por nó e
ΔQ_j = Q_j,alternativa − Q_j,referência (L/s) por ligação, no mesmo instante.
Funções puras: sem WNTR, banco ou interface; não alteram as séries recebidas.
"""

SIGNIFICANT_MCA = 0.1
SIGNIFICANT_LS = 0.1


def scenario_deltas(reference: dict, alternative: dict) -> dict:
    if reference["times_s"] != alternative["times_s"]:
        raise ValueError("Referência e alternativa exigem mesmos instantes, horizonte e passo")
    def compare(ref: dict, alt: dict) -> dict:
        common = sorted(set(ref) & set(alt))
        return {ident: {"ref": list(ref[ident]), "alt": list(alt[ident]),
                        "delta": [a - r for r, a in zip(ref[ident], alt[ident])]} for ident in common}
    return {
        "times_s": list(reference["times_s"]),
        "pressure": compare(reference["pressure_mca"], alternative["pressure_mca"]),
        "flow": compare(reference["flow_ls"], alternative["flow_ls"]),
        "only_alternative": {"nodes": sorted(set(alternative["pressure_mca"]) - set(reference["pressure_mca"])),
                             "links": sorted(set(alternative["flow_ls"]) - set(reference["flow_ls"]))},
        "only_reference": {"nodes": sorted(set(reference["pressure_mca"]) - set(alternative["pressure_mca"])),
                           "links": sorted(set(reference["flow_ls"]) - set(alternative["flow_ls"]))},
    }


def rows_at(deltas: dict, kind: str, index: int) -> list[dict]:
    """Linhas de um instante ordenadas pelo delta (maior queda primeiro)."""
    if not 0 <= index < len(deltas["times_s"]):
        raise IndexError("Instante fora do horizonte comparado")
    rows = [{"id": ident, "ref": item["ref"][index], "alt": item["alt"][index], "delta": item["delta"][index]}
            for ident, item in deltas[kind].items()]
    return sorted(rows, key=lambda row: (row["delta"], row["id"]))


def summary_at(deltas: dict, index: int) -> dict:
    nodes, links = rows_at(deltas, "pressure", index), rows_at(deltas, "flow", index)
    return {
        "time_s": deltas["times_s"][index],
        "largest_drop": nodes[0] if nodes and nodes[0]["delta"] < 0 else None,
        "largest_rise": nodes[-1] if nodes and nodes[-1]["delta"] > 0 else None,
        "nodes_changed": sum(abs(row["delta"]) >= SIGNIFICANT_MCA for row in nodes),
        "links_changed": sum(abs(row["delta"]) >= SIGNIFICANT_LS for row in links),
        "negative_alternative": sorted(row["id"] for row in nodes if row["alt"] < 0),
        "nodes": len(nodes), "links": len(links),
    }
