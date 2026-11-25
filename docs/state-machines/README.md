# State machines

Inventory of state machines in this project: explicit ones, and implicit ones identified but not yet migrated. This is a living index, not an ADR — update it in the same change that adds, migrates, or removes a machine. See [docs/ai/implicit-state-machines.md](../ai/implicit-state-machines.md) for the detection and remediation guide.

## Registry

| Machine | Code location | States | Transitions owned by | Status | Notes |
|---|---|---|---|---|---|
| Lead class | `src/tender_model/calls.py` | `hot`, `warm`, `cold` | `class_of` (pure function of the lead's facts and angles) | explicit | Derived on every run, never stored. Angles from `angles`; every combination of forecast crowding and win rate at that level is covered by tests. |
| Change-order link to award | `src/tender_model/eforms_original.py` (`resolve_award`), `src/tender_model/old_award.py` (`follow_old`); row `status` in `scripts/parse_change_orders.py` | route: `direct`, `via_modification`, `via_procedure` (eForms), `via_notice` (old forms), `f20_self` (contractor from the F20 itself), or a named failure (`not_fetched`, `xml_error`, `link_cycle`, `modification_link_unclear`, `no_award_in_procedure`, `several_awards_in_procedure`, `no_award_for_notice`, `several_awards_for_notice`, `chain_too_long`); row status `ok`, `notice_no_award`, `orig_missing`, `xml_missing`, `xml_error`, `unresolved_link` | `resolve_award` (route), `main` of the parse script (status) | explicit | `contractor` and `contractor_ambiguous` co-vary on a row (a name only when one firm): `deferred`, a one-shot data record, not a lifecycle; revisit if rows start being updated in place |

### Status values

- `explicit` — one state value, transitions in one place.
- `identified` — implicit; should be migrated. Add a next step or issue link.
- `deferred` — implicit; consciously left as-is. The Notes column must say why and what would trigger a revisit.

A migrated machine becomes `explicit`; note the migration in the row (e.g. "was three booleans") rather than keeping a separate status.

## Per-machine detail

When the table isn't enough, add a section below (or a file `docs/state-machines/<machine>.md` if it grows) using:

```md
### <Machine name>

- **Code**: `path/to/state.ts`
- **States**: `idle`, `loading`, `loaded`, `failed`
- **Events**: `FETCH`, `RESOLVE`, `REJECT`, `RESET`
- **Transitions**: `idle --FETCH--> loading`; `loading --RESOLVE--> loaded`; `loading --REJECT--> failed`; `any --RESET--> idle`
- **Why it was implicit**: `isLoading` + `isError` + `user` allowed eight combinations, four of them illegal.
- **Status**: identified
- **Next step**: migrate in <issue/PR>; keep the public `useUser()` API stable.
```

Keep it short: states, events, transitions, why, status, next step. Link to the code and the issue; don't duplicate the implementation.

## Keeping it honest

- An entry with no code link or next step is a wish. Either commit to it or mark it `deferred` with a reason.
- Don't list every boolean in the codebase. Only machines that are non-trivial or that someone might otherwise re-discover.
- When a feature and its machine are removed, delete the row.
