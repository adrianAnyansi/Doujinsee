import QtQuick

Rectangle {
    id: root
    color: popupBgColor
    clip: true
    property bool searchActive: false

    Column {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 8

        Item {
            id: headerRow
            width: parent.width
            height: 32

            Rectangle {
                id: searchBox
                anchors.left: parent.left
                anchors.right: toggleButton.left
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                height: parent.height
                radius: 4
                color: popupAltColor
                visible: root.searchActive

                TextInput {
                    id: searchInput
                    anchors.fill: parent
                    anchors.leftMargin: 8
                    anchors.rightMargin: 8
                    color: fontColor
                    font.family: fontName
                    font.pixelSize: 14
                    selectByMouse: true
                    clip: true
                    verticalAlignment: TextInput.AlignVCenter
                    onTextChanged: filterBridge.setSearchQuery(text)
                }

                Text {
                    anchors.fill: parent
                    anchors.leftMargin: 8
                    anchors.rightMargin: 8
                    text: "Filter Shelves"
                    color: "#c8c8c8"
                    font.family: fontName
                    font.pixelSize: 14
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                    visible: searchInput.text.length === 0
                }
            }

            Text {
                anchors.left: parent.left
                anchors.right: toggleButton.left
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                visible: !root.searchActive
                text: "Add Filter"
                color: fontColor
                font.family: fontName
                font.pixelSize: 16
                font.bold: true
                elide: Text.ElideRight
            }

            Rectangle {
                id: toggleButton
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                width: 28
                height: 28
                radius: 4
                color: toggleArea.pressed ? "gray" : (toggleArea.containsMouse ? "#6464ff64" : "transparent")

                Image {
                    anchors.centerIn: parent
                    width: 16
                    height: 16
                    source: visibleIconSource
                    fillMode: Image.PreserveAspectFit
                    smooth: true
                }

                MouseArea {
                    id: toggleArea
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        root.searchActive = !root.searchActive
                        if (root.searchActive) {
                            searchInput.forceActiveFocus()
                        } else {
                            searchInput.text = ""
                            filterBridge.setSearchQuery("")
                        }
                    }
                }
            }
        }

        ListView {
            id: filterList
            width: parent.width
            height: parent.height - headerRow.height - parent.spacing
            clip: true
            spacing: 6
            model: filterModel
            boundsBehavior: Flickable.StopAtBounds

            delegate: TagChip {
                width: ListView.view.width
                height: matched ? implicitHeight : 0
                visible: matched
                tagText: name
                chipColor: color
                chipTextColor: fontColor
                outlined: outlined
                iconSource: plusIconSource
                onIconClicked: filterBridge.activateFilter(index)
            }
        }
    }
}
