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

        WheelHandler {
            target: null
            onWheel: function(event) {
                var maxY = Math.max(0, rowView.contentHeight - rowView.height)
                rowView.contentY = Math.max(0, Math.min(maxY, rowView.contentY - event.angleDelta.y))
                vScrollBar.pulseActivity()
                event.accepted = true
            }
        }

        ScrollBar.vertical: TransparentScrollBar {
            id: vScrollBar
            trackColor: scrollBarTrackColor
            handleColor: scrollBarHandleColor
            barThickness: 10
            x: parent.width - width - 4
            y: 4
            height: parent.height - 8
        }

        onContentYChanged: root.updateVisibleRows()
        onHeightChanged: root.updateVisibleRows()
        onCountChanged: root.updateVisibleRows()
        Component.onCompleted: root.updateVisibleRows()

        delegate: Item {
            id: rowDelegateItem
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
                    model: rowDelegateItem.items.length

                    delegate: ReadableLibraryPanel {
                        required property int index
                        property var itemData: rowDelegateItem.items[index]

                        width: Math.max(itemData.cardWidth, implicitWidth)
                        height: Math.max(itemData.cardHeight, implicitHeight)
                        readableId: itemData.readableId
                        titleText: itemData.title
                        artistText: itemData.artistText
                        pageText: itemData.pageText
                        pageColor: itemData.pageColor
                        coverSource: itemData.coverSource
                        cornerColor: itemData.cornerColor
                        badgeColors: itemData.badgeColors
                        hoverColor: itemData.hoverColor
                        titleBg: itemData.titleBg
                        coverWidth: itemData.coverWidth
                        coverHeight: itemData.coverHeight
                    }
                }
            }
        }
    }
}