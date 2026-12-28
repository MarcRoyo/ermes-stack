# Continuing a coordinated forecast

The approved trajectory remains the reference. Reusing the coordinated engine preserves the original price reference, schedule dates, inflation rules, deadlines and return inputs. Restarting a new plan at month zero would shift those dates. A separate forecast engine would duplicate accounting rules.

```mermaid
flowchart LR
  ActualPools --> Cutoff
  FrozenPlan --> Cutoff
  Cutoff --> RemainingSchedule --> CoordinatedEngine --> Forecast
  Cutoff -->|unknown past event| Warning
```

Open at the actual completed close. Skip prior closes and dated events through the cutoff. Linked amounts establish completed or partial execution. An unconfirmed past event remains unknown and is excluded, with a warning. A confirmed early future event blocks continuation. No automatic catch-up. Check warnings before interpreting the result. Exhausted horizons, incompatible engines or incomplete attribution suppress the projection.

```mermaid
flowchart LR
  Baseline --> ExpectedClose --> CurrentDifference
  Actual --> CurrentDifference
  Actual --> Forecast --> FutureDifference
  Baseline --> ExpectedFuture --> FutureDifference
```

Current capital difference equals actual less expected at the same close and scope. Divide by comparable expected capital for a percentage only with a nonzero denominator. Forecast difference equals continued capital less frozen capital at the same future date. Goal differences require observed allocations to every associated pool. A forecast is conditional on unchanged strategy and does not revise an approval.

For month, year to date and cumulative windows, flow difference equals confirmed magnitude less planned magnitude. Spending uses requested amounts for comparison. To explain capital, use executed baseline outflows less confirmed outflows, inflow differences and negative fee and tax differences. The unexplained residual equals capital difference less all supported impacts. Without complete flow coverage leave the full comparable total difference unexplained. A separate balance bridge needs a real opening mark and complete flows. Residuals cannot identify investment performance.
