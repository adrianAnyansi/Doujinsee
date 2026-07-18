import QtQuick
import QtQuick.Controls

Rectangle {
    id: root
    color: libraryBgColor
    clip: true
    property int gridGap: 8

    function updateVisibleItems() {
        if (!libraryModel) {
            return
        }

        var cellWidth = Math.max(1, libraryModel.defaultCellWidth())
        var cellHeight = Math.max(1, libraryModel.defaultCellHeight())
        var stepW = Math.max(1, cellWidth + gridGap)
        var stepH = Math.max(1, cellHeight + gridGap)
        var columns = Math.max(1, Math.floor(gridView.width / stepW))
        var firstRow = Math.max(0, Math.floor(gridView.contentY / stepH) - 1)
        var visibleRows = Math.ceil(gridView.height / stepH) + 2
        var firstIndex = firstRow * columns
        var lastIndex = (firstRow + visibleRows) * columns
        libraryBridge.setVisibleRange(firstIndex, lastIndex)
    }

    GridView {
        id: gridView
        anchors.fill: parent
        objectName: "readableGridView"
        clip: true
        model: libraryModel
        cellWidth: Math.max(1, (libraryModel ? libraryModel.defaultCellWidth() : 1) + root.gridGap)
        cellHeight: Math.max(1, (libraryModel ? libraryModel.defaultCellHeight() : 1) + root.gridGap)
        boundsBehavior: Flickable.StopAtBounds

        WheelHandler {
            target: null
            onWheel: function(event) {
                var maxY = Math.max(0, gridView.contentHeight - gridView.height)
                gridView.contentY = Math.max(0, Math.min(maxY, gridView.contentY - event.angleDelta.y))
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

        onContentYChanged: root.updateVisibleItems()
        onWidthChanged: root.updateVisibleItems()
        onHeightChanged: root.updateVisibleItems()
        onCountChanged: root.updateVisibleItems()
        Component.onCompleted: root.updateVisibleItems()

        delegate: Item {
            property string readableIdRole: readableId
            property string titleRole: title
            property string artistTextRole: artistText
            property string pageTextRole: pageText
            property string pageColorRole: pageColor
            property string coverSourceRole: coverSource
            property string cornerColorRole: cornerColor
            property var badgeColorsRole: badgeColors
            property color hoverColorRole: hoverColor
            property color titleBgRole: titleBg
            property int cardWidthRole: cardWidth
            property int cardHeightRole: cardHeight
            property int coverWidthRole: coverWidth
            property int coverHeightRole: coverHeight

            width: cardWidthRole
            implicitHeight: cardPanel.implicitHeight
            height: Math.max(cardHeightRole, implicitHeight)

            ReadableLibraryPanel {
                id: cardPanel
                width: parent.width
                height: parent.height
                readableId: readableIdRole
                titleText: titleRole
                artistText: artistTextRole
                pageText: pageTextRole
                pageColor: pageColorRole
                coverSource: coverSourceRole
                cornerColor: cornerColorRole
                badgeColors: badgeColorsRole
                hoverColor: hoverColorRole
                titleBg: titleBgRole
                coverWidth: coverWidthRole
                coverHeight: coverHeightRole
            }
        }
    }
}