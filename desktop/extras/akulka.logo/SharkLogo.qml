import QtQuick
import QtQuick.Window
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// Кнопка меню Omarchy: акулья морда в квадрате. ЛКМ — меню, ПКМ — терминал.
BarWidget {
  id: root
  moduleName: "akulka.logo"

  // F — рамка (цвет панели), B — кожа, E — глаз, V — белое, K — пасть.
  readonly property var sprite: [
    "FFFFFFFFFFFFFFF",
    "F.............F",
    "F......B......F",
    "F.....BBB.....F",
    "F....BBBBB....F",
    "F...BBBBBBB...F",
    "F..BEBBBBBEB..F",
    "F..BBBBBBBBB..F",
    "F.BBVVVVVVVBB.F",
    "F.BVKVKVKVKVB.F",
    "F.BVKKKKKKKVB.F",
    "F..BVKVKVKVB..F",
    "F...BVVVVVB...F",
    "F.............F",
    "FFFFFFFFFFFFFFF"
  ]
  readonly property var palette: ({ "B": "#85a9c6", "E": "#0d0c10", "V": "#fbf1e6", "K": "#4a1f27" })
  readonly property var pixels: {
    var out = []
    for (var y = 0; y < sprite.length; y++)
      for (var x = 0; x < sprite[y].length; x++)
        if (sprite[y][x] !== ".") out.push({ x: x, y: y, c: sprite[y][x] })
    return out
  }
  readonly property real dpr: Screen.devicePixelRatio
  readonly property real unit: Math.max(1, Math.round(1.34 * dpr)) / dpr
  readonly property real side: sprite.length * unit

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    hasVisualContent: true
    labelVisible: false
    fixedWidth: root.vertical ? root.barSize : root.side + Style.space(8)
    fixedHeight: root.vertical ? root.side + Style.space(8) : root.barSize
    onPressed: function(b) {
      if (!root.bar) return
      if (b === Qt.RightButton) root.bar.run("xdg-terminal-exec")
      else root.bar.run("omarchy-shell shell toggle omarchy.menu '{\"menu\":\"root\"}'")
    }

    Item {
      width: root.side
      height: root.side
      x: Math.round((button.width - width) / 2 * root.dpr) / root.dpr
      y: Math.round((button.height - height) / 2 * root.dpr) / root.dpr
      scale: button.pressScale

      Repeater {
        model: root.pixels
        Rectangle {
          required property var modelData
          x: modelData.x * root.unit
          y: modelData.y * root.unit
          width: root.unit
          height: root.unit
          color: modelData.c === "F" ? button.foreground : root.palette[modelData.c]
          antialiasing: false
        }
      }
    }
  }
}
