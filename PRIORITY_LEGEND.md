# Priority System for PATCH_TODO_v2.md

## Priority Levels

- **P0 (Critical/Blocking)**: Must be completed first, blocks other work, core functionality
  - Foundation work (schema changes, core models)
  - Features that other tasks depend on
  - Critical path items

- **P1 (High/Important)**: Important for functionality, but not blocking
  - Quality features
  - Important enhancements
  - Core feature completion

- **P2 (Medium)**: Nice to have, can be deferred
  - Tests (unless critical)
  - Enhancements
  - Optional features
  - Documentation

- **P3 (Low/Optional)**: Can be deferred or skipped
  - Nice-to-have features
  - Optional enhancements
  - Documentation polish

## Priority Assignment Strategy

1. **Foundation First**: Schema/model changes are P0
2. **Dependencies Matter**: If Task B depends on Task A, A is P0, B is P1
3. **Core Features**: 80/20 menu system is P0
4. **Quality Gates**: P1 (important but not blocking)
5. **Tests**: Usually P2 (except critical path tests)
6. **Documentation**: P2 or P3

## Implementation Order Recommendation

1. All P0 tasks (in dependency order)
2. All P1 tasks
3. All P2 tasks (as time permits)
4. P3 tasks (optional, can defer)
