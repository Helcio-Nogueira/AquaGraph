"""UI de consulta; todo acesso ao banco passa pelos serviços somente de leitura."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import streamlit as st
from src.services.network_query import NetworkQueryService, pipe_detail


def shown(value):
    return "Desconhecido" if value is None else str(value)


def main():
    st.set_page_config(page_title="AquaGraph | Rede Net3", layout="wide")
    st.title("AquaGraph — Monitoramento Net3")
    st.caption("Setor único Net3 · Cadastro e histórico mock · Hidráulica simulada EPANET/WNTR")
    st.info("Demonstração sintética. Os dados não representam operação real de concessionária.")
    service = NetworkQueryService()
    runs = service.replays()
    if not runs:
        st.warning("Nenhuma reprodução disponível. Prepare o replay pelo procedimento de integração.")
        return
    replay = st.selectbox("Reprodução", [r["replay_id"] for r in runs], index=None, placeholder="Selecione uma reprodução")
    if replay is None:
        return
    st.button("Atualizar consulta")
    datasets = service.datasets(replay)
    if not datasets:
        st.warning("Sem cadastro complementar visível: nenhuma amostra liberada ou dataset ainda não importado/disponível.")
        return
    dataset = st.selectbox("Dataset complementar", datasets)
    snapshot = service.snapshot(replay, dataset)
    sample = snapshot["sample"]
    if sample is None:
        st.warning("Nenhuma amostra liberada. A consulta não inicia nem avança o relógio.")
        return
    st.caption(f"Estado: {snapshot['status']['state']} · Amostra {sample['sample_index']} · Instante simulado: {sample['simulated_at']}")
    st.caption(f"Origem hidráulica: {sample['source']} · Disponibilizada em: {sample['available_at']}")
    st.warning("Mapa geográfico indisponível: coordenadas Net3 de desenho, sem CRS comprovado. Consulta em lista.")
    problems = [r for r in snapshot["records"] if r["sem_vinculo"] or r["conflito"]]
    if problems:
        with st.expander("Registros sem vínculo ou com conflito"):
            st.json(problems)
    assets = [r for r in snapshot["records"] if r["kind"] == "atributos" and not r["sem_vinculo"] and not r["conflito"]]
    if not assets:
        st.warning("Nenhum trecho cadastral válido disponível neste instante.")
        return
    st.metric("Tubulações com cadastro visível", len(assets))
    pipe_id = st.selectbox("Trecho", sorted({r["trecho_id"] for r in assets}))
    detail = pipe_detail(snapshot, pipe_id)
    asset = detail["asset"]
    st.subheader("Cadastro complementar — origem mock")
    rows = [{"Campo": field, "Valor": shown(asset.get(field))} for field in
            ("material", "material_origem", "material_hipotese", "ano_instalacao", "data_instalacao", "idade_anos", "profundidade_m", "qualidade_cadastro", "atualizado_em")]
    st.dataframe(rows, hide_index=True)
    st.caption("Idade referida à data do dataset; estimativas sintéticas, não cadastro real.")
    st.subheader("Modelo hidráulico de referência — origem Net3")
    st.dataframe([{"Campo": k, "Valor": shown(v)} for k, v in asset.get("modelo_hidraulico", {}).items()], hide_index=True)
    st.subheader("Hidráulica liberada — origem simulado")
    if detail["link"] is None:
        st.info("Dados hidráulicos não disponíveis para este trecho.")
    else:
        link = detail["link"]
        hydraulic = [{"Grandeza": "Vazão (L/s)", "Valor": shown(link.get("flow_ls"))},
                     {"Grandeza": "Velocidade (m/s)", "Valor": shown(link.get("velocity_ms"))}]
        for node_id in (link["start_node_id"], link["end_node_id"]):
            hydraulic.append({"Grandeza": "Pressão no nó " + node_id + " (mca)", "Valor": shown(detail["endpoints"].get(node_id, {}).get("pressure_mca"))})
        st.dataframe(hydraulic, hide_index=True)
    st.subheader("Histórico e inventário disponíveis — origem mock")
    st.caption("Inventário acústico sem medição. Sem leituras SCADA disponíveis.")
    if detail["history"]:
        for record in detail["history"]:
            with st.expander(record["kind"] + " · " + record["record_id"]):
                st.json(record["data"])
    else:
        st.info("Sem histórico disponível para este trecho no instante liberado.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError):
        st.error("Não foi possível consultar a integração local. Verifique o PostgreSQL e a migração pelo procedimento documentado.")
