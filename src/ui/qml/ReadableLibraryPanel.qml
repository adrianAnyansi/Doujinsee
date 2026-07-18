import QtQuick

Rectangle {
    id: panel
    required property string readableId
    required property string titleText
    required property string artistText
    required property string pageText
    required property string pageColor
    required property string coverSource
    required property string cornerColor
    required property var badgeColors
    required property color hoverColor
    required property color titleBg
    required property int coverWidth
    required property int coverHeight
    property int horizontalPadding: 8
    property int verticalPadding: 8
    readonly property int minimumPanelHeight: panelColumn.implicitHeight + verticalPadding * 2
    implicitWidth: coverWidth + horizontalPadding * 2
    implicitHeight: minimumPanelHeight

    color: cardMouse.containsMouse ? hoverColor : "transparent"
    radius: 4

    Column {
        id: panelColumn
        anchors.fill: parent
        anchors.leftMargin: horizontalPadding
        anchors.rightMargin: horizontalPadding
        anchors.topMargin: verticalPadding
        anchors.bottomMargin: verticalPadding
        spacing: 4

        Item {
            width: coverWidth
            height: coverHeight

            Rectangle {
                anchors.fill: parent
                color: placeholderBg
                radius: 3
                visible: coverSource === ""
            }

            Image {
                anchors.centerIn: parent
                width: coverWidth
                height: coverHeight
                source: coverSource
                fillMode: Image.PreserveAspectFit
                smooth: true
                asynchronous: true
                cache: true
            }

            Rectangle {
                visible: cornerColor !== "transparent"
                x: 0
                y: 0
                width: 16
                height: 54
                color: cornerColor
                opacity: 0.9
            }

            Column {
                anchors.left: parent.left
                anchors.leftMargin: 6
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 6
                spacing: 4

                Repeater {
                    model: badgeColors
                    delegate: Rectangle {
                        width: 16
                        height: 16
                        radius: 8
                        color: modelData
                        opacity: 0.9
                    }
                }
            }

            Rectangle {
                anchors.right: parent.right
                anchors.rightMargin: 6
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 6
                width: 35
                height: 22
                radius: 5
                color: pageColor

                Text {
                    anchors.centerIn: parent
                    text: pageText
                    color: "snow"
                    font.bold: true
                    font.pixelSize: 12
                    font.family: fontName
                }
            }
        }

        Text {
            width: parent.width
            text: artistText
            color: "lightgray"
            font.family: fontName
            font.pixelSize: 12
            font.bold: true
            elide: Text.ElideRight
        }

        Rectangle {
            width: parent.width
            color: "transparent"
            implicitHeight: titleLabel.implicitHeight

            Text {
                id: titleLabel
                width: parent.width
                text: titleText
                style: Text.Raised
                color: "white"
                font.family: fontName
                font.pixelSize: 14
                font.bold: true
                elide: Text.ElideRight
                wrapMode: Text.NoWrap
            }
        }
    }

    MouseArea {
        id: cardMouse
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor

        onClicked: function(mouse) {
            if (mouse.button === Qt.MiddleButton) {
                libraryBridge.requestOpen(panel.readableId)
            } else if (mouse.button === Qt.RightButton) {
                libraryBridge.requestEdit(panel.readableId)
            }
        }

        onDoubleClicked: function(mouse) {
            if (mouse.button === Qt.LeftButton) {
                libraryBridge.requestRead(panel.readableId)
            }
        }
    }
}