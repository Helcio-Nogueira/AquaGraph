"""F01: entrada complementar validada, com rejeições explícitas e sem UI/banco."""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

from src.adapters.net3_inventory import pipe_details
from src.domain.models import Inspecao, Intervencao


VERSION = "1.0.0"
KINDS = ("atributos", "eventos", "inspecoes", "intervencoes", "sensores_acusticos")


def utc(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError("Timestamp exige timezone")
    return result.astimezone(timezone.utc)


def load_json(path):
    def invalid(value):
        raise ValueError("JSON contém número não finito: " + value)
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=invalid)


class ComplementaryAdapter:
    def load(self, directory: Path, inp: Path, provenance: Path) -> dict:
        directory = Path(directory)
        manifest_path = directory / "manifest.json"
        manifest = load_json(manifest_path)
        if (manifest.get("dataset_version") != 1 or manifest.get("generator_version") != "1.0.0"
                or manifest.get("fonte") != "mock" or manifest.get("sector_id") != "net3"
                or type(manifest.get("seed")) is not int):
            raise ValueError("Manifesto complementar incompatível")
        reference = utc(manifest["reference_time"])
        topology, network_hash = pipe_details(inp, provenance)
        if network_hash != manifest["network_sha256"]:
            raise ValueError("Mock pertence a outra rede")
        sources = {}
        for kind in KINDS:
            name = kind + ".json"
            path = directory / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["files"][name]:
                raise ValueError("Checksum divergente: " + name)
            rows = load_json(path)
            if not isinstance(rows, list) or len(rows) != manifest["counts"][name]:
                raise ValueError("Contagem divergente: " + name)
            sources[kind] = rows
        report = {"fonte": "mock", "data_importacao": datetime.now(timezone.utc).isoformat(),
                  "adapter_version": VERSION, "rejeitados": [], "conflitos": [], "sem_vinculo": []}
        records = []
        for kind, rows in sources.items():
            for position, raw in enumerate(rows):
                try:
                    data = dict(raw)
                    pipe_id = data["trecho_id"]
                    record_id = pipe_id if kind == "atributos" else data["id"]
                    if not isinstance(pipe_id, str) or not pipe_id or not isinstance(record_id, str) or not record_id:
                        raise ValueError("ID obrigatório")
                    if data.get("fonte") != "mock":
                        raise ValueError("Origem complementar deve ser mock")
                    for key in ("atualizado_em", "data_instalacao", "ocorrido_em", "data_inspecao", "data_inicio", "data_fim"):
                        if data.get(key) is not None:
                            data[key] = utc(data[key]).isoformat()
                    known = utc(data["atualizado_em"])
                    if known > reference:
                        raise ValueError("Registro posterior à referência do dataset")
                    if kind == "atributos":
                        material = data["material"]
                        if material is None and data["material_origem"] != "desconhecido":
                            raise ValueError("Material ausente exige origem desconhecido")
                        if material is not None and (data["material_origem"] != "estimativa" or not data.get("material_hipotese")):
                            raise ValueError("Material mock exige estimativa justificada")
                        installed = utc(data["data_instalacao"]) if data["data_instalacao"] else None
                        age = None if installed is None else reference.year - installed.year - ((reference.month, reference.day) < (installed.month, installed.day))
                        if installed is not None and (installed > known or data["ano_instalacao"] != installed.year):
                            raise ValueError("Instalação incoerente")
                        if data["idade_anos"] != age or (installed is None and data["ano_instalacao"] is not None):
                            raise ValueError("Idade/ano incoerentes")
                        depth = data["profundidade_m"]
                        if depth is not None and (type(depth) not in (int, float) or not math.isfinite(depth) or depth <= 0):
                            raise ValueError("Profundidade inválida")
                        if pipe_id in topology:
                            data["modelo_hidraulico"] = topology[pipe_id]
                    elif kind in ("inspecoes", "intervencoes"):
                        date_keys = ("data_inspecao", "atualizado_em") if kind == "inspecoes" else ("data_inicio", "data_fim", "atualizado_em")
                        model = Inspecao if kind == "inspecoes" else Intervencao
                        model(**{k: utc(v) if k in date_keys and v is not None else v for k, v in data.items()})
                    elif kind == "eventos" and data["tipo"] not in ("rompimento", "vazamento", "manutencao_preventiva"):
                        raise ValueError("Tipo de evento inválido")
                    elif kind == "sensores_acusticos":
                        if data.get("coordenadas") is not None or data.get("ultima_comunicacao") is not None or data.get("status_comunicacao") != "desativado" or "valor" in data:
                            raise ValueError("Inventário acústico não admite medição fictícia")
                    for key in ("ocorrido_em", "data_inspecao", "data_inicio", "data_fim"):
                        if data.get(key) and utc(data[key]) > known:
                            raise ValueError("Fato posterior ao conhecimento do registro")
                    records.append({"kind": kind, "record_id": record_id, "trecho_id": pipe_id,
                                    "known_at": known.isoformat(), "data": data,
                                    "sem_vinculo": pipe_id not in topology, "conflito": False})
                except (KeyError, TypeError, ValueError) as error:
                    report["rejeitados"].append({"arquivo": kind + ".json", "indice": position, "payload": raw, "motivo": str(error)})
        counts = Counter((r["kind"], r["record_id"]) for r in records)
        for record in records:
            record["conflito"] = counts[(record["kind"], record["record_id"])] > 1
            if record["conflito"]:
                report["conflitos"].append({"kind": record["kind"], "id": record["record_id"], "payload": record["data"], "fonte": "mock"})
            if record["sem_vinculo"]:
                report["sem_vinculo"].append({"kind": record["kind"], "id": record["record_id"], "trecho_id": record["trecho_id"]})
        # Vínculos e cronologia entre arquivos são explícitos, nunca por proximidade.
        by_key = {(r["kind"], r["record_id"]): r for r in records if not r["conflito"]}
        valid = []
        for record in records:
            data = record["data"]
            invalid = None
            for field, target in (("inspecao_id", "inspecoes"), ("intervencao_id", "intervencoes")):
                if data.get(field):
                    other = by_key.get((target, data[field]))
                    if other is None or other["trecho_id"] != record["trecho_id"]:
                        record["sem_vinculo"] = True
                        report["sem_vinculo"].append({"kind": record["kind"], "id": record["record_id"], "referencia": data[field]})
            asset = by_key.get(("atributos", record["trecho_id"]))
            if asset and asset["data"].get("data_instalacao"):
                for field in ("ocorrido_em", "data_inspecao", "data_inicio"):
                    if data.get(field) and utc(data[field]) < utc(asset["data"]["data_instalacao"]):
                        invalid = "Evento anterior à instalação"
            if invalid:
                report["rejeitados"].append({"arquivo": record["kind"] + ".json", "payload": data, "motivo": invalid})
            else:
                valid.append(record)
        report["contagens"] = dict(Counter(r["kind"] for r in valid))
        final_keys = {(r["kind"], r["record_id"]): r for r in valid if not r["conflito"]}
        for record in valid:
            for field, target in (("inspecao_id", "inspecoes"), ("intervencao_id", "intervencoes")):
                target_id = record["data"].get(field)
                other = final_keys.get((target, target_id))
                if target_id and (other is None or other["trecho_id"] != record["trecho_id"]):
                    record["sem_vinculo"] = True
                    report["sem_vinculo"].append({"kind": record["kind"], "id": record["record_id"], "referencia": target_id})
        return {"manifest": manifest, "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                "records": valid, "report": report}
