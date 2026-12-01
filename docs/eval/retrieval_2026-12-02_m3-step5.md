# Retrieval eval: m3-step5 (2026-12-02)

Repo `marshmallow`, 30 queries from `evals/retrieval/queries.json`. Hit = a needed chunk in the top 5. Time = search only (models loaded first).

| Mode | name | code | english | all | mean rank of hits | s/query (mean, p95) |
|---|---|---|---|---|---|---|
| keyword | 90% (9/10) | 60% (6/10) | 50% (5/10) | **67% (20/30)** | 2.6 | 0.01, 0.07 |
| vector | 90% (9/10) | 90% (9/10) | 80% (8/10) | **87% (26/30)** | 1.8 | 0.17, 0.26 |
| hybrid | 100% (10/10) | 100% (10/10) | 70% (7/10) | **90% (27/30)** | 1.5 | 0.17, 0.25 |
| rerank | 100% (10/10) | 90% (9/10) | 90% (9/10) | **93% (28/30)** | 1.6 | 2.70, 3.22 |

## Per query (rank of the first needed chunk, '-' = not in top 5)

| id | type | query | keyword | vector | hybrid | rerank |
|---|---|---|---|---|---|---|
| n01 | name | `register` | 2 | - | 2 | 2 |
| n02 | name | `get_class` | - | 1 | 1 | 1 |
| n03 | name | `set_value` | 2 | 2 | 1 | 1 |
| n04 | name | `ensure_text_type` | 1 | 1 | 1 | 1 |
| n05 | name | `_invoke_load_processors` | 3 | 1 | 1 | 1 |
| n06 | name | `_resolve_field_instance` | 1 | 1 | 1 | 1 |
| n07 | name | `make_error` | 3 | 2 | 1 | 2 |
| n08 | name | `callable_or_raise` | 2 | 1 | 1 | 1 |
| n09 | name | `timedelta_to_microseconds` | 4 | 1 | 1 | 1 |
| n10 | name | `_normalize_nested_options` | 3 | 2 | 2 | 1 |
| c01 | code | `class_registry.register(name, cls)` | 2 | 1 | 1 | 2 |
| c02 | code | `schema_class = class_registry.get_class(nested, all=False)` | - | 5 | 2 | 1 |
| c03 | code | `set_value(ret_d, key, value)` | 2 | 1 | 1 | 1 |
| c04 | code | `if many and not utils.is_collection(value):` | - | 1 | 3 | 2 |
| c05 | code | `return get_value(obj, attr, default)` | - | 3 | 4 | 3 |
| c06 | code | `self.inner = _resolve_field_instance(cls_or_instance)` | 3 | 1 | 1 | 2 |
| c07 | code | `self._invoke_field_validators(error_store=error_store, da...` | 3 | 4 | 1 | 2 |
| c08 | code | `if utils.is_iterable_but_not_string(processors):` | 5 | 2 | 2 | 2 |
| c09 | code | `super()._bind_to_schema(field_name, parent)` | - | 2 | 1 | - |
| c10 | code | `self._run_validator(validator, data, error_store=error_st...` | 3 | - | 4 | 2 |
| e01 | english | `registering a schema with the same name twice` | - | 2 | - | 4 |
| e02 | english | `decode bytes that are not valid utf-8` | - | 1 | 1 | 2 |
| e03 | english | `assign a value inside nested dicts using a dotted key lik...` | - | 1 | 1 | 1 |
| e04 | english | `check that a number is between a minimum and a maximum` | 2 | 1 | 1 | 2 |
| e05 | english | `reject a string whose length is too short or too long` | 4 | 2 | 1 | 1 |
| e06 | english | `value must be one of a fixed set of allowed choices` | 2 | 2 | 1 | 1 |
| e07 | english | `build a schema class on the fly from a dictionary of fields` | 3 | 1 | 1 | 1 |
| e08 | english | `serialize only one field of a nested schema instead of th...` | - | - | - | 2 |
| e09 | english | `collect validation errors from several fields into one di...` | - | - | - | - |
| e10 | english | `decorator that marks a method as a schema-level validator` | 2 | 5 | 2 | 1 |
