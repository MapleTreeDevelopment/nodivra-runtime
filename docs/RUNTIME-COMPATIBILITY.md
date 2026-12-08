# Runtime compatibility and sun offsets

## Runtime 0.21.1

This is an additive source release. It does not migrate saved graphs, replace blocks, change wires or remove time offsets. The application version and signing configuration are unchanged.

Comparing public Runtime 0.19.0 (`cc5fe61001cc03c7826c612cb23e540846089861`) with 0.21.0 (`9ebf305bb84c83d0dc7e9104c5bdca3ea66620ac`) shows that `SignalBridge` rejected nonzero sun offsets in both versions. The old “Runtime 0.1 … without offset” error also came from the Mac application's local validation. A runtime update alone cannot change that installed application's validator. Both corrected sources are required for editing and transferring these graphs.

## Preserved behavior

- Zero-offset day/night blocks continue reading `sun.sun` as before, including polar day/night behavior. No polling is added for them.
- The published `plc.astroClock:v1` definition, coordinates, offsets and implementation are unchanged.
- Timers, saved graph identifiers, checkpoint format and wiring remain unchanged.
- Older, still-supported block versions remain executable. “Aktualisierung empfohlen” is advisory and does not invalidate a graph. No automatic upgrade is performed.
- A genuinely unsupported configuration is still reported explicitly. Never hide an error by ignoring an offset or treating unknown input as `false`.

## Sun conditions with an offset

The engine validates a bounded, data-only sun condition. Signed offsets up to 24 hours are accepted as `HH:MM[:SS]`, whole seconds or duration objects whose total is whole seconds. A stable internal input key deduplicates identical conditions across automations.

The transport asks Home Assistant's read-only WebSocket `test_condition` endpoint to evaluate the normalized condition. It sends no service calls, scripts or templates. Home Assistant uses its own location, time zone and solar calculations. This matches the semantics documented at https://www.home-assistant.io/conditions/sun/ : negative offsets move a boundary earlier; a sunset-to-sunrise condition spans midnight. The endpoint requires an administrator-authorized HA connection.

The transport refreshes active conditions approximately once per second, independently of the 100-ms execution cycle, with at most four requests in flight. Two-second request deadlines, strict Boolean responses and connection-generation checks reject late or invalid data. Values older than five seconds expire to unknown. This is not a subsecond scheduling facility; under load changes can arrive later.

Missing answers leave the affected signal unknown. These derived inputs do not block checkpoint restoration. Other input and unconfirmed-action recovery rules are unchanged. Existing graph logic controls propagation to downstream branches. Diagnostics identify the missing HA answer. Local simulation offers an explicit condition-result input; it does not pretend to calculate actual solar boundaries.

## Compatibility notices and future releases

`RuntimeValidation` adds optional `sunConditions` and `notices` fields. Existing clients can ignore them. The runtime advertises `conditions.sun-offset.v1`; the new app checks this before transferring graphs requiring it to older runtimes.

The app shows advisory notices in the block inspector, transfer/activation views and the update overview. Newer catalog versions may produce an update recommendation while the saved version is retained. The overview checks the inventory using the app/catalog currently available; it is not proof that an unknown future binary will execute every graph.

Release policy:

1. Keep released block definitions and implementations. Add a new version for changed semantics.
2. Put incompatible changes in a prominent `### Breaking Changes` changelog section, including affected blocks, behavior, migration and rollback requirements.
3. Keep advisory notices separate from validity errors. Do not blanket-disable a graph for an optional upgrade.
4. Require a deliberate user action for a migration, retaining the previous graph and showing changed parameters before transfer.
5. Test saved old graphs, boundaries, missing inputs and checkpoint restoration before a compiled release.

If a stored automation fails validation after restart, its actual validation message is retained in the runtime and a compatibility event is logged instead of only a generic waiting message. No checkpoint is discarded.

## Validation status

Python tests mock the read-only HA endpoint; they never connect to real devices. Swift tests cover unchanged horizon behavior, signed offset preservation, malformed inputs, independent signals, saved catalog version retention, the frozen 0.19 astronomical-clock definition and off-delay checkpoint restoration. Swift syntax can be checked without building. Compiled Swift tests, macOS UI verification and a live HA check remain pending while builds are prohibited.

The current add-on Dockerfile still compiles Swift locally on the HA host during installation. A source publication does not create prebuilt ARM64/AMD64 images; such images require a separately authorized build workflow.
