# Monthly contribution capacity

A planning context contains one constant assumption in the reporting currency. The start and optional end are inclusive. Payments occur on calendar month ends. Review the [resource model](financial-resource-model.md) for identity and lifecycle.

## What to confirm

Open the planning resource workspace, for example with “Quina capacitat d'aportació mensual tinc?”. Choose **Consulta el pressupost** for a specific YYYY-MM, or **Consulta el diari** for the last 3, 6 or 12 completed calendar months. Review the status, period and coverage. **Confirma la capacitat** lets you select the pending reference, retain an adopted reference or supply a manual assumption. Enter the signed monthly surplus, a nonnegative safety margin and the effective dates. An observation lookup leaves the existing confirmed assumption unchanged. **Desa el context** is a separate confirmed write.

A budget reference uses existing monthly income less applicable expense lines. History uses the same category classification, signs, exclusions, import checks and usable-month mean as the projection workspace. Missing observations cannot contribute zeros. Partial coverage is labelled. Negative reference values can be adopted here. The original projection contribution still requires a nonnegative value. Neither source measures cash-flow change, liquidity or future income.

## Commitments

Add named monthly commitments with their inclusion state. Only additional commitments reduce the surplus. Included commitments already reduce the reference or manual assumption. An unknown inclusion state suppresses both totals until clarified. To correct a commitment, remove it and add the corrected entry. When changing the surplus basis, review the inclusion states again. No transactions are inferred or generated.

```mermaid
flowchart TD
  O[Optional dated reference] --> A[Explicit signed monthly assumption]
  A --> C{Inclusion known for all commitments?}
  C -->|No| U[Capacity unverified]
  C -->|Yes| N[Subtract additional commitments and safety margin once]
  N --> D[Display signed net]
  D --> M[Maximum available is positive net or zero]
```

For 1,200 surplus, 150 additional commitments and a 200 margin, net and available capacity are both 850. Concurrent 350, 250 and 300 contributions exceed capacity by 50. For a negative net the signed deficit remains visible alongside zero new contribution capacity.

Validation uses a date sweep over the first eligible month end and the first month end after each inclusive end. Each row applies until the next change. Outside the capacity window the amount is unknown. Dates without a scheduled month end cannot establish a recurring payment. Capital and monthly limits remain distinct. Future changes to the surplus need explicit time segments in a later contract.

## Dated plan capacity

[Coordinated plans](financial-plans.md) start with this net capacity. Inclusive dated overrides replace it at applicable month-ends. Each active schedule contributes once. Missing capacity, overlapping overrides and periods of excess demand require review. No automatic release follows a purchase.
