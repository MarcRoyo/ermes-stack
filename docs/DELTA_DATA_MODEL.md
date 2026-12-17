# Modelo de datos Delta de Ermes

El agente financiero guarda cuentas, patrimonio, movimientos y reglas de categorización en Delta Lake. El servidor MCP consulta esas tablas y también mantiene sus propias tablas Delta de conversaciones y capturas web.

| Área | Directorio en el host | Directorio en el contenedor |
| --- | --- | --- |
| Datos financieros | `${ERMES_DATA_ROOT}/financial-agent/data` | `/data` en `financial-agent`, `/financial-data` en `mcp-server` |
| Tablas propias de MCP | `${ERMES_DATA_ROOT}/mcp/mcp-delta-data` | `/home/user/app/delta_data` en `mcp-server` |
| Configuración financiera JSON | `${ERMES_DATA_ROOT}/config-agent` | `/financial-config` en `mcp-server` |

Cada tabla Delta tiene su propio directorio, con datos Parquet y un registro de transacciones en `_delta_log`. Los esquemas JSON de configuración se usan para validar entradas e importaciones.

## Relaciones financieras

El diagrama usa los nombres físicos de las tablas y columnas. Las cardinalidades representan el modelo de la aplicación. Las claves y los vínculos se validan en los flujos que los escriben y pueden faltar en datos históricos. `intitutions` e `intitution_id` son los nombres físicos usados para las instituciones.

```mermaid
erDiagram
    intitutions |o--o{ assets : "institution_id"
    intitutions |o--o{ liabilities : "institution_id"
    assets |o..o{ financial_goals : "scope_id si scope_type = asset"
    assets ||--o| bank_accounts : "asset_id"
    assets ||--o| investment_accounts : "asset_id"
    assets |o--o{ investment_accounts : "cash_account_asset_id"
    assets |o--o{ brokerage_investment_accounts : "settlement_account_asset_id"
    assets |o--o{ liabilities : "related_asset_id"
    investment_accounts ||--o| managed_investment_accounts : "investment_account_id"
    investment_accounts ||--o| brokerage_investment_accounts : "investment_account_id"
    bank_accounts |o--o{ journal_entries : "iban = account_number"
    data_imports |o--o{ journal_entries : "import_id"
    categories |o--o{ journal_entries : "category_id"
    categories |o--o{ categories : "parent_id"
    category_rules }o..o{ categories : "then.category_id en rules_json"
```

- **Instituciones y cuentas bancarias.** `assets.institution_id` apunta a `intitutions.intitution_id`. La cuenta bancaria se une a su activo por `asset_id`. El alta y la edición sincronizan la moneda entre ambos registros. Cada cuenta requiere un activo exclusivo de tipo `bank_account`. El alias y el estado se consultan y editan en `assets.alias` y `assets.status`. El activo guarda `institution_short_name` a partir de `intitutions.short_name` (máximo 25 caracteres).
- **Cuentas de inversión.** Cada `investment_accounts` apunta a un activo de tipo `investment_account`. Según `investment_account_type` (`managed` o `brokerage`), la cuenta tiene una única fila en la tabla de su subtipo. Los vínculos de efectivo y liquidación apuntan a `assets.asset_id`. Las carteras gestionadas se listan uniendo subtipo, cuenta de inversión y activo.
- **Movimientos y saldo.** La relación con la cuenta bancaria usa el IBAN normalizado. Un movimiento importado puede existir sin una cuenta registrada. `bank_accounts.last_journal_entry_balance` copia el saldo del último movimiento identificado para esa cuenta. El orden para decidir cuál es el último usa fecha de operación, fecha valor, fecha de importación e ID del movimiento.
- **Importación y categorías.** `journal_entries.import_id` identifica el lote que introdujo la fila. `category_id` puede estar vacío y `category_name` conserva el nombre en el movimiento para mostrarlo en las consultas. `categories.parent_id` permite organizar categorías en una jerarquía.
- **Reglas.** Cada fila de `category_rules` guarda una revisión del conjunto de reglas. Una regla puede referenciar una categoría mediante `then.category_id` dentro de `rules_json`. El evaluador aplica las reglas al categorizar una selección de movimientos.

## Esquema financiero

Los UUID se almacenan como `string`. Las fechas de movimiento son `date` y los timestamps se manejan en UTC. Los importes y saldos usan `decimal(20,2)`. Los rendimientos y la volatilidad usan `decimal(20,8)`.

| Tabla | Identificador y referencias | Resto de campos |
| --- | --- | --- |
| `intitutions` | `intitution_id` | `short_name`, `official_name` |
| `assets` | `asset_id` (UUIDv7), `institution_id` | `alias`, `description`, `asset_type`, `institution_short_name`, `currency`, `external_code`, `status`, `created_at`, `updated_at` |
| `liabilities` | `liability_id`, `institution_id`, `related_asset_id` | `name`, `liability_type`, `currency`, `external_code`, `status`, `created_at`, `updated_at` |
| `budgets` | `budget_id` (UUIDv7) | `name`, `period_start`, `period_end`, `currency`, `expected_income`, `planned_savings`, `status`, `approved_at`, `created_at`, `updated_at` |
| `financial_goals` | `financial_goal_id` (UUIDv7), `scope_id` | `name`, `description`, `plan`, `goal_type`, `scope_type`, `target_value`, `target_currency`, `target_date`, `comparison_operator`, `warning_tolerance`, `status`, `created_at`, `updated_at` |
| `bank_accounts` | `bank_account_id`, `iban`, `asset_id` | `account_holder`, `bic`, `currency`, `account_type`, `last_journal_entry_balance` |
| `investment_accounts` | `investment_account_id`, `asset_id`, `cash_account_asset_id` | `investment_account_type`, `account_code`, `created_at`, `updated_at` |
| `managed_investment_accounts` | `managed_investment_account_id`, `investment_account_id` | `risk_profile`, `management_model`, `benchmark`, `current_value`, `total_contributions`, `total_withdrawals`, `total_withholdings`, `time_weighted_return`, `money_weighted_return`, `annualized_volatility`, `valuation_at`, `created_at`, `updated_at` |
| `brokerage_investment_accounts` | `brokerage_investment_account_id`, `investment_account_id`, `settlement_account_asset_id` | `brokerage_account_code`, `current_market_value`, `cash_balance`, `unrealized_gain_loss`, `realized_gain_loss`, `valuation_at`, `created_at`, `updated_at` |
| `journal_entries` | `record_id`, `import_id`, `category_id`, `account_number` | `operation_date`, `value_date`, `description`, `amount`, `balance`, `reference_1`, `reference_2`, `currency`, `account_holder`, `imported_at`, `category_name`, `record_fingerprint` |
| `data_imports` | `import_id` | `target_table`, `source_system`, `source_scope`, `file_name`, `file_hash`, `status`, `total_records`, `inserted_records`, `duplicate_records`, `rejected_records`, `conflicting_records`, `created_at`, `completed_at`, `error_message` |
| `categories` | `id`, `parent_id` | `name`, `type`, `description`, `is_active`, `sort_order` |
| `category_rules` | `revision` | `schema_version`, `rules_json`, `created_at` |

La importación registra su estado y sus contadores en `data_imports`. `journal_entries.record_fingerprint` sirve para detectar movimientos repetidos. `source_scope` describe el ámbito del lote y puede contener varios números de cuenta.

### Presupuestos por periodo

`list_budgets` ordena por inicio descendente. `create_budget` crea la tabla con la primera escritura confirmada. `edit_budget` identifica el presupuesto por UUIDv7 o nombre único y conserva los campos omitidos. Ambas escrituras requieren confirmación.

| Campo | Tipo Delta | Obligatorio | Regla |
|---|---|---|---|
| budget_id | STRING | Sí | UUIDv7 generado por el agente |
| name | STRING | Sí | Nombre con contenido |
| period_start | DATE | Sí | Inicio incluido |
| period_end | DATE | Sí | Fin incluido, igual o posterior al inicio |
| currency | STRING | No | En mayúsculas |
| expected_income | DECIMAL(20,2) | No | Ingresos previstos |
| planned_savings | DECIMAL(20,2) | No | Ahorro previsto |
| status | STRING | Sí | `draft` por defecto, `approved`, `closed` o `cancelled` |
| approved_at | TIMESTAMP | No | UTC al aprobar. Se conserva al cerrar o cancelar y se borra al volver a borrador |
| created_at | TIMESTAMP | Sí | UTC al crear |
| updated_at | TIMESTAMP | Sí | UTC al crear o modificar |

### Objetivos financieros

La skill `create_financial_goal` solicita confirmación antes de guardar. El estado inicial es `active`.
El campo opcional `description` describe el resultado deseado. Antes de confirmar se puede indicar la estrategia con «Pla: ...». Se guarda como texto opcional en `plan`. Para compras futuras o metas sin indicador explícito se usa `project`. Se muestran el importe, el plazo y el estado sin atribuir saldos ni ejecutar operaciones.

La skill `list_financial_goals_with_status` distingue el estado guardado (`active`, `completed`, `cancelled`) del resultado de comparar el valor actual con la meta (`gte`, `lte`, `eq`). La consulta no modifica el estado. El margen de aviso es un importe absoluto en la divisa del objetivo.

| Ámbito | Valor de `scope_id` |
| --- | --- |
| `global` | Nulo |
| `asset` | UUID de `assets.asset_id`. El chat admite también un alias inequívoco. |
| `asset_type` | UUIDv5 de `urn:ermes:asset-type:<asset_type>` con el espacio de nombres URL. Agrupa todos los activos del mismo tipo. |

El cálculo solo incluye activos vigentes. Usa el último saldo bancario para `cash_value` y los valores de las carteras gestionadas y de corretaje para `investment_value`. Los tipos `asset_value` y `net_worth` requieren todas las valoraciones del ámbito en una misma divisa. Los pasivos aún carecen de saldo pendiente. El listado avisa cuando faltan datos para `liability_value` o para el patrimonio neto con pasivos activos.

### Migración bancaria

Con los servicios antiguos detenidos y una copia de seguridad, ejecutar `task bank-accounts:link-assets` desde `ermes-agents` antes de iniciar la versión nueva. La operación conserva los estados de los activos vinculados y retira `bank_accounts.is_active`.

### Ejemplo de consulta

Este listado une las cuentas y sus activos mediante el identificador estable y muestra el nombre de la institución cuando está registrada.

```sql
SELECT
    b.asset_id, a.alias, a.description, a.asset_type, a.status, a.institution_short_name,
    b.bank_account_id, b.iban, b.last_journal_entry_balance
FROM bank_accounts AS b
JOIN assets AS a ON a.asset_id = b.asset_id
ORDER BY a.institution_short_name, b.iban;
```

## Otras tablas Delta de MCP

| Tabla | Qué guarda | Columnas |
| --- | --- | --- |
| `chat_conversation_data` | Una fila por mensaje. `session_id` agrupa los mensajes de la conversación y `user_id` identifica al usuario en el registro. | `capture_time`, `session_id`, `user_id`, `who_talks`, `message` |
| `web_scraping_data` | Una fila por par clave-valor de una captura web. El escritor crea la tabla al guardar la primera captura con datos. | `capture_time`, `data_type`, `data_key`, `data_value` |

En ambas tablas, `capture_time` es un timestamp UTC y el resto de columnas son cadenas. Los esquemas de MCP no declaran claves primarias ni relaciones con las tablas financieras.

## Referencias en el código

| Componente | Dónde se define |
| --- | --- |
| Montajes y rutas | `ermes-stack/compose.yml` |
| Esquemas de cuentas, movimientos y patrimonio | `ermes-agents/agents/financial-agent/` en `bank_accounts.py`, `journal_entries.py` y `patrimony_admin.py` |
| Categorías y reglas | `ermes-agents/agents/financial-agent/` en `categories.py`, `category_rules_admin.py` y `docs/category-rules.md` |
| Instituciones, altas y ediciones | `ermes-mcp/financial_records.py` |
| Consultas y categorización | `ermes-mcp/financial_datasets.py` y `ermes-mcp/category_rule_evaluator.py` |
| Conversaciones y capturas web | `ermes-mcp/MCPCustomServer.py` |
