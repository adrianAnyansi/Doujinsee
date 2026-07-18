import QtQuick
import QtQuick.Controls.Basic

ScrollBar {
    id: root
    property color trackColor: "transparent"
    property color handleColor: scrollBarHandleColor
    property int barThickness: 10
    property int handleMinExtent: 10
    readonly property int effectiveThickness: Math.max(10, barThickness)
    readonly property int effectiveHandleMinExtent: Math.max(10, handleMinExtent)
    readonly property real availableExtent: orientation === Qt.Vertical ? height : width
    property bool wheelActive: false

    function pulseActivity() {
        wheelActive = true
        wheelActiveTimer.restart()
    }

    policy: ScrollBar.AsNeeded
    visible: true
    padding: 0
    width: orientation === Qt.Vertical ? effectiveThickness : implicitWidth
    height: orientation === Qt.Horizontal ? effectiveThickness : implicitHeight
    minimumSize: availableExtent > 0 ? Math.min(1.0, effectiveHandleMinExtent / availableExtent) : 0

    implicitWidth: orientation === Qt.Vertical ? effectiveThickness : 0
    implicitHeight: orientation === Qt.Horizontal ? effectiveThickness : 0

    background: Rectangle {
        color: root.trackColor
        radius: root.effectiveThickness / 2
    }

    contentItem: Rectangle {
        implicitWidth: root.orientation === Qt.Vertical ? root.effectiveThickness : root.effectiveHandleMinExtent
        implicitHeight: root.orientation === Qt.Horizontal ? root.effectiveThickness : root.effectiveHandleMinExtent
        radius: root.effectiveThickness / 2
        color: root.handleColor
        opacity: (root.hovered || root.pressed || root.active || root.wheelActive) ? 1.0 : 0.0

        Behavior on opacity {
            NumberAnimation {
                duration: 400
                easing.type: Easing.OutCubic
            }
        }
    }

    Timer {
        id: wheelActiveTimer
        interval: 280
        repeat: false
        onTriggered: root.wheelActive = false
    }
}