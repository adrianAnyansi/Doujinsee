import QtQuick
import QtQuick.Controls

Rectangle {
    id: root
    color: libraryBgColor
    clip: true

    function updateVisibleRows() {
        if (!libraryModel) {
            return
        }
        var rowHeight = Math.max(1, libraryModel.defaultRowHeight())
        if (libraryModel.rowCount() > 0) {
            rowHeight = Math.max(1, libraryModel.rowHeightAt(0))
        }
        var step = Math.max(1, rowHeight + rowView.spacing)
        var firstRow = Math.max(0, Math.floor(rowView.contentY / step) - 1)
        var visibleCount = Math.ceil(rowView.height / step) + 2
        libraryBridge.setVisibleRange(firstRow, firstRow + visibleCount)
    }

    ListView {
        id: rowView
        anchors.fill: parent
        objectName: "readableRowView"
        clip: true
        spacing: 8
        cacheBuffer: 1200
        model: libraryModel
        boundsBehavior: Flickable.StopAtBounds

        ScrollBar.vertical: ScrollBar {
            policy: ScrollBar.AlwaysOn
            active: true
            visible: true
        }

        onContentYChanged: root.updateVisibleRows()
        onHeightChanged: root.updateVisibleRows()
        onCountChanged: root.updateVisibleRows()
        Component.onCompleted: root.updateVisibleRows()

        delegate: Item {
            required property var items
            required property int rowHeight
            required property int rowInset
            required property int rowSpacing

            width: ListView.view.width
            height: rowHeight

            Row {
                anchors.top: parent.top
                anchors.left: parent.left
                x: rowInset
                spacing: rowSpacing

                Repeater {
                    model: items

                    delegate: ReadableLibraryPanel {
                        width: modelData.cardWidth
                        height: modelData.cardHeight
                        readableId: modelData.readableId
                        titleText: modelData.title
                        artistText: modelData.artistText
                        pageText: modelData.pageText
                        pageColor: modelData.pageColor
                        coverSource: modelData.coverSource
                        cornerColor: modelData.cornerColor
                        badgeColors: modelData.badgeColors
                        hoverColor: modelData.hoverColor
                        titleBg: modelData.titleBg
                        coverWidth: modelData.coverWidth
                        coverHeight: modelData.coverHeight
                    }
                }
            }
        }
    }
}