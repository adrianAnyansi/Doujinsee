import QtQuick

Rectangle {
    id: chip
    property string tagText: ""
    property string chipColor: "red"
    property string chipTextColor: "snow"
    property bool outlined: false
    property url iconSource: ""
    signal iconClicked()

    implicitHeight: 24
    radius: 5
    color: chipColor
    border.width: outlined ? 1 : 0
    border.color: outlined ? "white" : "transparent"

    Row {
        anchors.fill: parent
        anchors.leftMargin: 8
        anchors.rightMargin: 4
        spacing: 6

        Text {
            id: chipLabel
            width: Math.max(0, chip.width - iconButton.width - 24)
            anchors.verticalCenter: parent.verticalCenter
            text: chip.tagText
            color: chip.chipTextColor
            font.family: fontName
            font.pixelSize: 13
            elide: Text.ElideRight
        }

        Rectangle {
            id: iconButton
            width: 20
            height: parent.height
            radius: 4
            color: iconArea.pressed ? "gray" : (iconArea.containsMouse ? "#6464ff64" : "transparent")

            Image {
                anchors.centerIn: parent
                width: 12
                height: 12
                source: chip.iconSource
                fillMode: Image.PreserveAspectFit
                smooth: true
            }

            MouseArea {
                id: iconArea
                anchors.fill: parent
                hoverEnabled: true
                onClicked: chip.iconClicked()
            }
        }
    }
}
