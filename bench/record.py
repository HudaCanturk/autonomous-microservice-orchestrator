#!/usr/bin/env python3
"""RunRecord oluşturma, şema doğrulama ve yazma.

Kayıt, bench/schema/run_record.schema.json ile YAZMADAN ÖNCE doğrulanır.
Doğrulama başarısızsa dosya yazılmaz (jsonschema hatası yükselir).
"""
import json
import pathlib

import jsonschema

SCHEMA_PATH = pathlib.Path(__file__).resolve().parent / "schema" / "run_record.schema.json"
_SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
_VALIDATOR = jsonschema.Draft202012Validator(_SCHEMA)


def validate(record: dict) -> None:
    """Şemaya uymazsa jsonschema.ValidationError yükseltir."""
    _VALIDATOR.validate(record)


def write(record: dict, out_dir) -> pathlib.Path:
    """Doğrular, sonra runs/<campaign_id>/<run_id>.json olarak yazar."""
    validate(record)  # geçmezse buraya yazılmaz
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{record['run_id']}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
