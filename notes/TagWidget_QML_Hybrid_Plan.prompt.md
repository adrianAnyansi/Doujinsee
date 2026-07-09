## Plan: Hybrid QML TagWidget Bridge

Replace the current QWidget-rendered TagWidget visuals with a QML-rendered component while preserving the existing Python TagWidget public API and parent-widget usage. The migration will keep current constructors, methods, and signal semantics unchanged so existing QWidget parents continue working without refactors.

**Steps**
1. Phase 1: Baseline and compatibility contract
2. Enumerate and lock the TagWidget API contract to preserve: constructor args (`text`, `background_color`, `rounded`, `showCloseBtn`, `boldText`, `outline`, `icon`), signal (`closeTagSgl`), methods (`setTag`, `getTag`), and current sizing behavior (`fixedHeight=24`, minimum size, size policy). This prevents parent-module changes and defines pass/fail parity checks.
3. Capture icon-path expectations from existing `IconLibrary` + `getDataFile` behavior so QML receives a resolved file path and still uses the current icon assets.
4. Phase 2: Add QML component and Python bridge wrapper
5. Add a dedicated QML file for the tag view (root item with label + optional close button) that accepts properties for text, colors, radius, outline, icon source, close-button visibility, and text boldness.
6. Add a Python-facing bridge object (QObject) exposing `pyqtProperty` values and a close-click signal for QML-to-Python event propagation.
7. Refactor `TagWidget` in [src/ui/UIWidgets.py](src/ui/UIWidgets.py#L1561) to host QML via `QQuickWidget` (or equivalent Quick container), bind bridge properties into QML, and map QML close action to existing `closeTagSgl`.
8. Keep existing `TagWidget` method signatures and constructor defaults exactly as-is; internally update state through bridge properties so all current call sites continue to work unchanged.
9. Phase 3: Integration and packaging safety
10. Add imports and initialization needed for Qt Quick widgets in [src/ui/UIWidgets.py](src/ui/UIWidgets.py#L1), ensuring fallback logging when QML fails to load.
11. Ensure runtime resource lookup supports local execution and packaged execution for the new QML file/icon paths.
12. Update PyInstaller spec data entries in [Doujinsee.spec](Doujinsee.spec#L1) to include the new QML directory/file so packaged builds render tags correctly.
13. Phase 4: Parity validation across existing consumers
14. Validate no calling-code changes are required in current consumers: [src/ui/SearchFilterModule.py](src/ui/SearchFilterModule.py#L173), [src/ui/ReadableEditModule.py](src/ui/ReadableEditModule.py#L283), [src/ui/UIUtilityModule.py](src/ui/UIUtilityModule.py#L23), and test harness usage in [src/WidgetBidgetWindow.py](src/WidgetBidgetWindow.py#L50).
15. Verify behavior parity for each consumer path: tag creation, dynamic text/color updates via `setTag`, close-button presence/absence, and close signal wiring.
16. Verify sizing/layout parity in list and flow contexts to ensure no clipping or spacing regressions.

**Relevant files**
- [src/ui/UIWidgets.py](src/ui/UIWidgets.py#L1561) — Refactor `TagWidget` into a QWidget wrapper around a QML-rendered tag while preserving external API.
- [src/ui/SearchFilterModule.py](src/ui/SearchFilterModule.py#L173) — Consumer compatibility validation for default tags and close signal handling.
- [src/ui/ReadableEditModule.py](src/ui/ReadableEditModule.py#L283) — Consumer compatibility validation for repeated tag instances in editor panel.
- [src/ui/UIUtilityModule.py](src/ui/UIUtilityModule.py#L23) — Compatibility validation for layout helper that creates/reuses `TagWidget` instances.
- [src/WidgetBidgetWindow.py](src/WidgetBidgetWindow.py#L50) — Manual smoke-test entry for direct tag usage scenarios.
- [Doujinsee.spec](Doujinsee.spec#L1) — Include QML assets in packaged builds.
- [src/ui/qml/TagWidget.qml](src/ui/qml/TagWidget.qml) — New QML visual implementation for tag rendering (to be added).

**Verification**
1. Run app in dev mode and confirm all existing tag UIs render and behave as before (close button events, text/color updates, show/hide close button).
2. Exercise Search Filter screens to confirm `defaultTag` creation and `closeTagSgl` callbacks remain unchanged in behavior.
3. Exercise readable tag editing flow to confirm repeated tag creation and updates remain stable without parent-layout changes.
4. Build with PyInstaller and run packaged app to confirm QML file loads and icons render in packaged output.
5. Compare pre/post visual behavior for rounding, outline, hover/pressed close-button feedback, and minimum sizing.

**Decisions**
- Chosen approach: Option 1 hybrid bridge (QML visual rendered inside existing QWidget-based `TagWidget`).
- In scope: TagWidget internals, QML asset addition, bridge wiring, packaging updates, parity testing.
- Out of scope: Migrating parent widgets/layouts to QML, replacing tag lists with QML delegates, broad Qt Quick architecture changes.

**Further Considerations**
1. `boldText` is currently accepted but not applied in QWidget styling; recommendation is to make it functional in QML now to preserve intent while keeping backward compatibility.
2. For low-risk rollout, keep old QWidget styling path behind a temporary fallback flag until parity is confirmed in packaged builds.