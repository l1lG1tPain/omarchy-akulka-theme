import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// Кэт: помощник по системе и хабам. ЛКМ — меню, ПКМ — сразу агент.
BarWidget {
  id: root
  moduleName: "akulka.kitten"

  readonly property var catSprite: [
    "..G.......PP.PP",
    ".GKG.....GPPpPP",
    ".GGGGGGGGGPP.PP",
    "GGDGGDGDGGGDG..",
    "GGGGGGGGGGGGG..",
    "GGEEGGGGGEEGG..",
    "GGEEGGGGGEEGG..",
    "GWWWWWNWWWWWG..",
    ".WWWWWWWWWWW...",
    "..WWWWWWWWW...."
  ]
  readonly property var sharkSprite: [
    "............DD.............",
    "...........DDDDD.........DD",
    "..........BBBBBBB.......DDD",
    "..LLLLLLLLLLLLLLLL......BBB",
    "BBBBEEBBBGBGBBBBBBBB...BBB.",
    "BBBBBBBBBGBGBBBBBBBBBBBBB..",
    ".VVVVVBBBGBGBBBBBBBBBBBBB..",
    "...BBWWWWWWWWWWWWWBB...BBB.",
    "......BDDDDDWWWWWBB.....DDD",
    "........DDDDD............DD",
    "..........GGGG............."
  ]
  readonly property var catColors: ({
    "G": "#c3b2a0", "D": "#7d6f63", "W": "#f7efe7", "E": "#1b1712",
    "N": "#e58fa8", "K": "#e58fa8", "P": "#f27aa8", "p": "#b94a74"
  })
  readonly property var sharkColors: ({
    "B": "#85a9c6", "D": "#5f7f9d", "L": "#b4cde0", "W": "#e6d3bf",
    "V": "#fbf1e6", "G": "#3f566e", "E": "#0d0c10"
  })
  readonly property color pink: "#f27aa8"
  readonly property color blue: "#85a9c6"
  readonly property color ink: Commons.Color.popups.text

  readonly property real dpr: Screen.devicePixelRatio
  readonly property real unit: Math.max(1, Math.round(1.34 * dpr)) / dpr
  readonly property string home: Quickshell.env("HOME")
  readonly property string cli: home + "/kitten/bin/kitten"

  property bool menuOpen: false
  property string tab: "home"
  property string hint: ""
  property string openTopic: ""
  property var hubs: []
  property var topics: []
  property var github: ({ "gh": true, "accounts": [] })
  property bool accountsOpen: false
  property string active: ""
  property string layoutMode: ""
  property bool blink: false

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
  function t(key) { return strings.t(key) }

  function close() { menuOpen = false }

  property var people: ({ "users": [], "greeter": false })
  property bool usersOpen: false
  property var updates: ({ "possible": false })
  // Пакеты Omarchy обновляет только администратор.
  readonly property bool admin: people.users.some(u => u.current && u.admin)
  property var power: ({ "laptop": false, "lid": false, "awake": false })
  property var ui: ({})
  property var keys: ({})
  function shown(key) { return ui[key] !== false }
  // Имена, по которым Omarchy открывает меню хоткеем.
  readonly property bool opened: menuOpen
  function open() { if (!menuOpen) toggleMenu() }
  // Скрытая Кэт появляется, только пока открыто меню.
  visible: shown("cat.bar") || menuOpen

  // Меняет настройку или клавиши и перечитывает их.
  function change(args) {
    if (changeProc.running) return
    changeProc.command = ["python3", cli].concat(args)
    changeProc.running = true
  }

  function go(page, topic) {
    tab = page
    openTopic = topic
    hint = ""
    pages.contentY = 0
  }

  function toggleMenu() {
    menuOpen = !menuOpen
    hint = ""
    if (!menuOpen) return
    hubsProc.running = true
    layoutProc.running = true
    guideProc.running = true
    accountsProc.running = true
    uiProc.running = true
    usersProc.running = true
    powerProc.running = true
    updateProc.running = true
  }

  function setPower(mode) {
    if (powerChange.running) return
    powerChange.command = ["python3", cli, "power", mode, "toggle"]
    powerChange.running = true
  }

  // Команды запускаются списком аргументов, без оболочки.
  function terminal(args) {
    close()
    Quickshell.execDetached(["omarchy-launch-tui", "--app-id=org.omarchy.kitten"].concat(args))
  }

  // Плавающее окно ждёт нажатия клавиши. Оболочке достаются только постоянные строки
  // и имена хабов, которые kitten уже проверил по шаблону.
  function floating(command) {
    close()
    Quickshell.execDetached(["omarchy-launch-floating-terminal-with-presentation", command])
  }

  function run(args) {
    close()
    Quickshell.execDetached(args)
  }

  function hubCommand(name, command) {
    floating("\"$HOME/kitten/bin/kitten\" hub " + name + " " + command)
  }

  Process {
    id: hubsProc
    command: ["python3", root.cli, "json"]
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          var data = JSON.parse(text)
          root.hubs = data.hubs
          root.active = data.active
        } catch (e) {
          console.warn("akulka.kitten: список хабов", e)
        }
      }
    }
  }

  Process {
    id: guideProc
    command: ["python3", root.cli, "guide", "--json"]
    stdout: StdioCollector {
      onStreamFinished: { try { root.topics = JSON.parse(text) } catch (e) { console.warn("akulka.kitten: инструкции", e) } }
    }
  }

  Process {
    id: accountsProc
    command: ["python3", root.cli, "accounts", "--json"]
    stdout: StdioCollector {
      onStreamFinished: { try { root.github = JSON.parse(text) } catch (e) { console.warn("akulka.kitten: аккаунты", e) } }
    }
  }

  // Меняет активный аккаунт gh и перечитывает список.
  Process {
    id: switchProc
    onExited: accountsProc.running = true
  }

  Process {
    id: uiProc
    running: true
    command: ["python3", root.cli, "ui", "--json"]
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          var data = JSON.parse(text)
          root.ui = data.ui
          root.keys = data.keys
        } catch (e) {
          console.warn("akulka.kitten: настройки", e)
        }
      }
    }
  }

  Process {
    id: changeProc
    onExited: uiProc.running = true
  }

  // Изменения из терминала подхватываются сразу.
  FileView {
    path: root.home + "/.config/akulka/ui.json"
    watchChanges: true
    printErrors: false
    onFileChanged: uiProc.running = true
  }

  Process {
    id: usersProc
    command: ["python3", root.cli, "users", "--json"]
    stdout: StdioCollector {
      onStreamFinished: { try { root.people = JSON.parse(text) } catch (e) { console.warn("akulka.kitten: пользователи", e) } }
    }
  }

  // Раз в час спрашиваем; в сеть команда ходит не чаще раза в день.
  Timer {
    interval: 3600000
    running: true
    repeat: true
    triggeredOnStart: true
    onTriggered: if (!updateProc.running) updateProc.running = true
  }

  // Обновление из пакета темы есть не везде: у автора кнопки нет.
  Process {
    id: updateProc
    command: ["python3", root.cli, "update", "--json"]
    stdout: StdioCollector {
      onStreamFinished: { try { root.updates = JSON.parse(text) } catch (e) { console.warn("akulka.kitten: обновления", e) } }
    }
  }

  Process {
    id: powerProc
    command: ["python3", root.cli, "power", "--json"]
    stdout: StdioCollector {
      onStreamFinished: { try { root.power = JSON.parse(text) } catch (e) { console.warn("akulka.kitten: крышка и экран", e) } }
    }
  }

  Process {
    id: powerChange
    onExited: powerProc.running = true
  }

  Process {
    id: layoutProc
    command: ["python3", root.cli, "layout"]
    stdout: StdioCollector { onStreamFinished: root.layoutMode = text.trim() }
  }

  implicitWidth: visible ? button.implicitWidth : 0
  implicitHeight: visible ? button.implicitHeight : 0

  // Моргает, пока на неё смотрят.
  Timer {
    running: (button.tooltipHovered || root.menuOpen) && Style.duration(1) > 0
    interval: root.blink ? 160 : 2200
    repeat: true
    onTriggered: root.blink = !root.blink
    onRunningChanged: if (!running) root.blink = false
  }

  component PixelArt: Item {
    id: art
    property var sprite: []
    property var colors: ({})
    property real px: 2
    property bool blinking: false
    width: sprite.length ? sprite[0].length * px : 0
    height: sprite.length * px

    Repeater {
      model: {
        var out = []
        for (var y = 0; y < art.sprite.length; y++)
          for (var x = 0; x < art.sprite[y].length; x++)
            if (art.sprite[y][x] !== ".") out.push({ x: x, y: y, c: art.sprite[y][x] })
        return out
      }
      Rectangle {
        required property var modelData
        x: modelData.x * art.px
        y: modelData.y * art.px
        width: art.px
        height: art.px
        color: art.blinking && modelData.c === "E" && modelData.y === 5 ? art.colors.G : art.colors[modelData.c]
        antialiasing: false
      }
    }
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    hasVisualContent: true
    labelVisible: false
    fixedWidth: root.vertical ? root.barSize : 15 * root.unit + Style.space(8)
    fixedHeight: root.vertical ? 15 * root.unit + Style.space(8) : root.barSize
    tooltipText: root.t("tooltip") + (root.updates.available ? "\n" + root.t("update.ready") : "")
    onPressed: function(b) {
      if (b === Qt.RightButton) root.terminal([root.cli])
      else root.toggleMenu()
    }

    PixelArt {
      sprite: root.catSprite
      colors: root.catColors
      px: root.unit
      blinking: root.blink
      x: Math.round((button.width - width) / 2 * root.dpr) / root.dpr
      y: Math.round((button.height - height) / 2 * root.dpr) / root.dpr
      scale: button.pressScale
    }

    // Точка: вышло свежее оформление.
    Rectangle {
      visible: root.updates.available === true
      width: Style.space(6)
      height: width
      radius: width / 2
      color: root.pink
      border.width: 1
      border.color: "#0d0c10"
      anchors.right: parent.right
      anchors.top: parent.top
      anchors.topMargin: Style.space(3)
    }
  }

  component Label: Text {
    textFormat: Text.PlainText
    elide: Text.ElideRight
    color: root.ink
    font.family: button.fontFamily
    font.pixelSize: Style.font.body
  }

  component Header: Label {
    opacity: 0.55
    font.bold: true
    topPadding: Style.space(4)
  }

  // Карточка с подсветкой: пока на неё наведён курсор, Кэт объясняет её в облачке.
  component Card: Rectangle {
    id: card
    property string say: ""
    property color tint: root.pink
    property bool selected: false
    property bool clickable: true
    readonly property bool hovered: hover.hovered
    signal clicked()
    radius: Style.space(10)
    color: Qt.alpha(tint, selected ? 0.2 : (hovered ? 0.14 : 0.06))
    border.width: 1
    border.color: Qt.alpha(tint, selected ? 0.9 : (hovered ? 0.6 : 0.18))
    clip: true

    Behavior on color { ColorAnimation { duration: Style.duration(120) } }

    HoverHandler {
      id: hover
      cursorShape: card.clickable ? Qt.PointingHandCursor : Qt.ArrowCursor
      onHoveredChanged: {
        if (hovered && card.say !== "") root.hint = card.say
        else if (!hovered && root.hint === card.say) root.hint = ""
      }
    }

    TapHandler { enabled: card.clickable; onTapped: card.clicked() }
  }

  component Pill: Card {
    id: pill
    property string label: ""
    width: pillText.implicitWidth + Style.space(20)
    height: Style.space(26)
    radius: height / 2
    Label { id: pillText; anchors.centerIn: parent; text: pill.label }
  }

  // Квадратная плитка: значок и подпись.
  component Tile: Card {
    id: tile
    property string icon: ""
    property string label: ""
    height: Style.space(54)

    Column {
      anchors.centerIn: parent
      width: parent.width - Style.space(6)
      spacing: Style.space(2)
      Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: tile.icon; color: tile.tint; font.pixelSize: Style.font.heading }
      Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: tile.label; font.pixelSize: Style.font.bodySmall }
    }
  }

  // Плитка-переключатель: яркая, пока блок показывается.
  component Toggle: Tile {
    property string key: ""
    selected: root.shown(key)
    opacity: selected ? 1 : 0.5
    label: root.t("ui." + key)
    say: root.t(selected ? "ui.item.hide" : "ui.item.show")
    onClicked: root.change(["toggle", key])
  }

  // Круглая кнопка из одного значка; что она делает, говорит Кэт.
  component Orb: Card {
    id: orb
    property string icon: ""
    width: Style.space(52)
    height: width
    radius: width / 2
    border.width: selected ? 2 : 1
    scale: hovered ? 1.08 : 1
    onSayChanged: if (hovered) root.hint = say

    Behavior on scale { NumberAnimation { duration: Style.duration(120) } }

    Label {
      anchors.centerIn: parent
      text: orb.icon
      color: orb.tint
      opacity: orb.selected || orb.hovered ? 1 : 0.7
      font.pixelSize: Style.font.heading * 1.2
    }
  }

  // Широкая карточка с крупным маскотом на фоне.
  component Banner: Card {
    id: banner
    property string title: ""
    property string subtitle: ""
    property var sprite: []
    property var colors: ({})
    property real artPx: Style.space(4)
    height: Style.space(62)

    PixelArt {
      sprite: banner.sprite
      colors: banner.colors
      px: banner.artPx
      anchors.right: parent.right
      anchors.rightMargin: -Style.space(10)
      anchors.verticalCenter: parent.verticalCenter
      opacity: banner.hovered ? 0.45 : 0.22
    }

    Column {
      anchors.left: parent.left
      anchors.leftMargin: Style.space(12)
      anchors.right: parent.right
      anchors.rightMargin: Style.space(12)
      anchors.verticalCenter: parent.verticalCenter
      spacing: Style.space(3)
      Label { width: parent.width; text: banner.title; font.bold: true; color: banner.tint }
      Label { width: parent.width; text: banner.subtitle; opacity: 0.75; font.pixelSize: Style.font.bodySmall }
    }
  }

  // KeyboardPanel берёт клавиатуру при открытии, поэтому меню закрывается по Esc.
  KeyboardPanel {
    id: popup
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.menuOpen
    contentWidth: popup.fittedContentWidth(Style.space(420))
    contentHeight: popup.fittedContentHeight(Style.space(640))
    focusTarget: escCatcher

    PanelKeyCatcher {
      id: escCatcher
      anchors.fill: parent
      onCloseRequested: root.close()

      Item {
        anchors.fill: parent

        Column {
          id: top
          width: parent.width
          spacing: Style.space(8)

          // Кэт и облачко с объяснением.
          Item {
            width: parent.width
            height: Style.space(86)

            PixelArt {
              id: mascot
              sprite: root.catSprite
              colors: root.catColors
              px: Style.space(5)
              blinking: root.blink
              anchors.left: parent.left
              anchors.verticalCenter: parent.verticalCenter
            }

            Rectangle {
              width: Style.space(10)
              height: width
              rotation: 45
              color: bubble.color
              anchors.horizontalCenter: bubble.left
              anchors.verticalCenter: bubble.verticalCenter
            }

            Rectangle {
              id: bubble
              anchors.left: mascot.right
              anchors.leftMargin: Style.space(14)
              anchors.right: parent.right
              height: parent.height
              radius: Style.space(12)
              color: Qt.tint(Commons.Color.popups.background, Qt.alpha(root.pink, 0.13))

              Label {
                anchors.fill: parent
                anchors.margins: Style.space(10)
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.Wrap
                maximumLineCount: 4
                font.pixelSize: Style.font.bodySmall
                text: root.hint !== "" ? root.hint : root.t("say." + root.tab)
              }
            }
          }

          Row {
            id: tabs
            width: parent.width
            spacing: Style.space(6)
            Repeater {
              model: ["home", "hubs", "guide", "view"]
              Card {
                required property string modelData
                width: (tabs.width - tabs.spacing * 3) / 4
                height: Style.space(28)
                radius: height / 2
                selected: root.tab === modelData
                onClicked: { root.tab = modelData; pages.contentY = 0 }
                Label { anchors.centerIn: parent; text: root.t("tab." + parent.modelData); font.bold: parent.selected }
              }
            }
          }
        }

        Label {
          id: keyHint
          anchors.bottom: parent.bottom
          width: parent.width
          opacity: 0.55
          font.pixelSize: Style.font.bodySmall
          text: root.keys.catMenu || root.keys.catTerm
            ? "󰌌  " + [root.keys.catMenu ? root.keys.catMenu + " " + root.t("keys.menu") : "",
                       root.keys.catTerm ? root.keys.catTerm + " " + root.t("keys.term") : ""].filter(Boolean).join("  ·  ")
            : "󰌌  " + root.t("keys.none")
        }

        Flickable {
          id: pages
          anchors.top: top.bottom
          anchors.topMargin: Style.space(10)
          anchors.bottom: keyHint.top
          anchors.bottomMargin: Style.space(8)
          width: parent.width
          contentHeight: ({ "home": homePage, "hubs": hubsPage, "guide": guidePage, "view": viewPage })[root.tab].implicitHeight
          clip: true
          boundsBehavior: Flickable.StopAtBounds

          Column {
            id: homePage
            visible: root.tab === "home"
            width: pages.width
            spacing: Style.space(8)

            Row {
              id: roles
              width: parent.width
              spacing: Style.space(8)
              Banner {
                width: (roles.width - roles.spacing) / 2
                tint: root.blue
                onClicked: root.go("hubs", "")
                title: root.t("shark.title"); subtitle: root.t("shark.text"); say: root.t("shark.say")
                sprite: root.sharkSprite; colors: root.sharkColors; artPx: Style.space(3)
              }
              Banner {
                width: (roles.width - roles.spacing) / 2
                onClicked: root.go("guide", "who")
                title: root.t("cat.title"); subtitle: root.t("cat.text"); say: root.t("cat.say")
                sprite: root.catSprite; colors: root.catColors
              }
            }

            Banner {
              width: parent.width
              selected: true
              title: root.t("agent.title"); subtitle: root.t("agent.text"); say: root.t("agent.say")
              sprite: root.catSprite; colors: root.catColors; artPx: Style.space(5)
              onClicked: root.terminal([root.cli])
            }

            Header { visible: root.shown("cat.windows"); text: root.t("windows") }

            Row {
              id: windows
              visible: root.shown("cat.windows")
              width: parent.width
              spacing: Style.space(8)
              Repeater {
                model: [
                  { "mode": "dwindle", "icon": "󰕰" },
                  { "mode": "scrolling", "icon": "󰹳" },
                  { "mode": "floating", "icon": "󰖲" }
                ]
                Tile {
                  required property var modelData
                  width: (windows.width - windows.spacing * 2) / 3
                  icon: modelData.icon
                  label: root.t("win." + modelData.mode)
                  say: root.t("win." + modelData.mode + ".say")
                  selected: root.layoutMode === modelData.mode
                  onClicked: root.run(["python3", root.cli, "layout", modelData.mode])
                }
              }
            }

            Header { visible: root.shown("cat.system"); text: root.t("system") }

            Row {
              visible: root.shown("cat.system")
              id: system
              width: parent.width
              spacing: Style.space(8)
              readonly property real tileWidth: (width - spacing * 3) / 4
              Tile { width: system.tileWidth; icon: "󰸌"; label: root.t("theme"); say: root.t("theme.say"); onClicked: root.run(["omarchy-shell", "shell", "summon", "omarchy.image-picker", "{\"source\":\"themes\"}"]) }
              Tile { width: system.tileWidth; icon: "󰸉"; label: root.t("wallpaper"); say: root.t("wallpaper.say"); onClicked: root.run(["omarchy", "theme", "bg", "next"]) }
              Tile { width: system.tileWidth; icon: "󰄬"; label: root.t("check"); say: root.t("check.say"); onClicked: root.floating("\"$HOME/kitten/bin/kitten\" check") }
              Tile {
                width: system.tileWidth; icon: "󰚰"; label: root.t("update")
                visible: root.admin || root.updates.possible
                say: root.t(root.admin ? "update.say" : "cat.update.say")
                onClicked: root.floating("\"$HOME/kitten/bin/kitten\" " + (root.admin ? "upgrade" : "update"))
              }
            }

            Pill {
              visible: root.shown("cat.system") && root.updates.possible && root.admin
              label: "󰚰 " + root.t("cat.update"); say: root.t("cat.update.say")
              onClicked: root.floating("\"$HOME/kitten/bin/kitten\" update")
            }

            // Свёрнуто: нужно редко, а действия требуют пароль администратора.
            Card {
              visible: root.shown("cat.users")
              width: parent.width
              height: usersBody.implicitHeight + Style.space(20)
              clickable: false

              Column {
                id: usersBody
                x: Style.space(10)
                y: Style.space(10)
                width: parent.width - Style.space(20)
                spacing: Style.space(6)

                Item {
                  width: parent.width
                  height: usersHead.implicitHeight
                  Column {
                    id: usersHead
                    width: parent.width
                    spacing: Style.space(2)
                    Label { width: parent.width; font.bold: true; color: root.pink; text: (root.usersOpen ? "▾ " : "▸ ") + "󰀄  " + root.t("users.title") }
                    Label {
                      width: parent.width
                      opacity: 0.65
                      font.pixelSize: Style.font.bodySmall
                      wrapMode: Text.Wrap
                      text: root.t("users.summary")
                    }
                  }
                  MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                      root.usersOpen = !root.usersOpen
                      if (root.usersOpen) usersScroll.restart()
                    }
                  }
                }

                Timer {
                  id: usersScroll
                  interval: 60
                  onTriggered: pages.contentY = Math.max(0, pages.contentHeight - pages.height)
                }

                Column {
                  visible: root.usersOpen
                  width: parent.width
                  spacing: Style.space(6)

                  // Каждый пользователь — своя строка: кто это и что с ним можно сделать.
                  Repeater {
                    model: root.people.users
                    Card {
                      id: person
                      required property var modelData
                      width: parent.width
                      height: Style.space(46)
                      clickable: false
                      selected: modelData.current
                      say: modelData.current ? root.t("users.me.say") : ""

                      Column {
                        anchors.left: parent.left
                        anchors.leftMargin: Style.space(10)
                        anchors.right: personActions.left
                        anchors.rightMargin: Style.space(8)
                        anchors.verticalCenter: parent.verticalCenter
                        Label { width: parent.width; font.bold: true; text: (person.modelData.current ? "● " : "○ ") + person.modelData.name }
                        Label {
                          width: parent.width
                          opacity: 0.65
                          font.pixelSize: Style.font.bodySmall
                          text: (person.modelData.current ? root.t("users.role.me") + " · " : "")
                                + root.t(person.modelData.admin ? "users.role.admin" : "users.role.user")
                        }
                      }

                      Row {
                        id: personActions
                        anchors.right: parent.right
                        anchors.rightMargin: Style.space(8)
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: Style.space(6)
                        Pill {
                          visible: !person.modelData.current && root.people.greeter
                          label: "󰍃 " + root.t("users.login"); say: root.t("users.switch.say")
                          onClicked: root.floating("\"$HOME/kitten/bin/kitten\" user switch")
                        }
                        // имя уже проверено по шаблону в users.py
                        Pill {
                          visible: person.modelData.removable
                          tint: "#cf5f66"
                          label: "󰆴 " + root.t("users.remove"); say: root.t("users.remove.say")
                          onClicked: root.floating("\"$HOME/kitten/bin/kitten\" user remove " + person.modelData.name)
                        }
                      }
                    }
                  }

                  // Только у автора: остальные берут обновления своей кнопкой.
                  Card {
                    visible: !root.updates.possible && root.people.users.length > 1 && root.admin
                    width: parent.width
                    height: Style.space(46)
                    say: root.t("users.update.say")
                    onClicked: root.floating("\"$HOME/kitten/bin/kitten\" user update")

                    Label {
                      id: shareIcon
                      anchors.left: parent.left
                      anchors.leftMargin: Style.space(12)
                      anchors.verticalCenter: parent.verticalCenter
                      color: root.pink
                      font.pixelSize: Style.font.body * 1.5
                      text: "󰚰"
                    }
                    Column {
                      anchors.left: shareIcon.right
                      anchors.leftMargin: Style.space(12)
                      anchors.right: parent.right
                      anchors.rightMargin: Style.space(10)
                      anchors.verticalCenter: parent.verticalCenter
                      Label { width: parent.width; font.bold: true; text: root.t("users.update") }
                      Label { width: parent.width; opacity: 0.65; font.pixelSize: Style.font.bodySmall; text: root.t("users.update.sub") }
                    }
                  }

                  Rectangle { width: parent.width; height: 1; color: Qt.alpha(root.pink, 0.25) }

                  Pill {
                    visible: !root.people.greeter
                    width: parent.width
                    tint: "#e6c08a"
                    label: root.t("users.screen"); say: root.t("users.screen.say")
                    onClicked: root.floating("\"$HOME/kitten/bin/kitten\" greeter install")
                  }
                  Pill {
                    width: parent.width
                    height: Style.space(30)
                    label: "+ " + root.t("users.add"); say: root.t("users.add.say")
                    onClicked: root.floating("\"$HOME/kitten/bin/kitten\" user add")
                  }
                  Row {
                    id: usersHelp
                    width: parent.width
                    spacing: Style.space(6)
                    Pill { width: (usersHelp.width - usersHelp.spacing) / 2; tint: "#e6c08a"; label: root.t("users.trouble"); say: root.t("users.trouble.say"); onClicked: root.go("guide", "trouble") }
                    Pill { width: (usersHelp.width - usersHelp.spacing) / 2; label: root.t("gh.help"); say: root.t("users.help.say"); onClicked: root.go("guide", "users") }
                  }
                }
              }
            }

            Header { visible: root.shown("cat.power"); text: root.t("power") }

            // Высота с запасом: кнопка под курсором немного растёт.
            Item {
              visible: root.shown("cat.power")
              width: parent.width
              height: Style.space(60)

              Row {
                anchors.centerIn: parent
                spacing: Style.space(24)
                Orb {
                  visible: root.power.laptop
                  tint: root.blue
                  icon: "󰌢"
                  selected: root.power.lid
                  say: root.t(selected ? "power.lid.on" : "power.lid.off")
                  onClicked: root.setPower("lid")
                }
                Orb {
                  tint: "#e6c08a"
                  icon: "󰅶"
                  selected: root.power.awake
                  say: root.t(selected ? "power.awake.on" : "power.awake.off")
                  onClicked: root.setPower("awake")
                }
                Orb {
                  icon: "󰶐"
                  say: root.t("power.screen")
                  onClicked: root.run(["python3", root.cli, "power", "screen-off"])
                }
              }
            }
          }

          Column {
            id: hubsPage
            visible: root.tab === "hubs"
            width: pages.width
            spacing: Style.space(8)

            Header { text: root.t("hubs.mine") }

            Repeater {
              model: root.hubs
              Card {
                id: hub
                required property var modelData
                readonly property bool isActive: modelData.path === root.active
                width: hubsPage.width
                height: hubBody.implicitHeight + Style.space(20)
                tint: modelData.cat ? root.pink : root.blue
                selected: false
                clickable: false

                PixelArt {
                  sprite: hub.modelData.cat ? root.catSprite : root.sharkSprite
                  colors: hub.modelData.cat ? root.catColors : root.sharkColors
                  px: Style.space(3)
                  anchors.right: parent.right
                  anchors.top: parent.top
                  anchors.margins: Style.space(8)
                  opacity: 0.3
                }

                Column {
                  id: hubBody
                  x: Style.space(10)
                  y: Style.space(10)
                  width: parent.width - Style.space(20)
                  spacing: Style.space(6)

                  Label { width: parent.width; font.bold: true; text: hub.modelData.name + (hub.isActive ? "  ·  ● " + root.t("hub.main") : "") }
                  Label { width: parent.width; opacity: 0.55; font.pixelSize: Style.font.bodySmall; elide: Text.ElideMiddle; text: hub.modelData.path.replace(root.home, "~") }

                  Flow {
                    width: parent.width
                    spacing: Style.space(6)
                    Pill { tint: hub.tint; label: root.t("hub.open"); say: root.t("hub.open.say"); onClicked: root.terminal([hub.modelData.path + "/bin/kit"]) }
                    Pill { tint: hub.tint; label: root.t("hub.check"); say: root.t("hub.check.say"); onClicked: root.hubCommand(hub.modelData.name, "check") }
                    Pill { tint: hub.tint; label: root.t("hub.usage"); say: root.t("hub.usage.say"); onClicked: root.hubCommand(hub.modelData.name, "usage") }
                    Pill { tint: hub.tint; visible: !hub.isActive; label: root.t("hub.use"); say: root.t("hub.use.say"); onClicked: root.run(["python3", root.cli, "use", hub.modelData.name]) }
                  }
                }
              }
            }

            Header { text: root.t("hubs.new") }

            Banner {
              width: parent.width
              tint: root.blue
              title: "+ AkulkaHub"; subtitle: root.t("new.shark.text"); say: root.t("new.say")
              sprite: root.sharkSprite; colors: root.sharkColors
              onClicked: root.floating("\"$HOME/kitten/bin/kitten\" new")
            }

            Banner {
              width: parent.width
              title: "+ CatHub"; subtitle: root.t("new.cat.text"); say: root.t("new.say")
              sprite: root.catSprite; colors: root.catColors; artPx: Style.space(5)
              onClicked: root.floating("\"$HOME/kitten/bin/kitten\" new --cat")
            }

            // Свёрнуто, пока не откроют: с одним аккаунтом или без GitHub это не нужно.
            Card {
              id: accounts
              width: parent.width
              height: accountsBody.implicitHeight + Style.space(20)
              tint: root.blue
              clickable: false

              Column {
                id: accountsBody
                x: Style.space(10)
                y: Style.space(10)
                width: parent.width - Style.space(20)
                spacing: Style.space(6)

                Item {
                  width: parent.width
                  height: accountsHead.implicitHeight
                  Column {
                    id: accountsHead
                    width: parent.width
                    spacing: Style.space(2)
                    Label { width: parent.width; font.bold: true; color: root.blue; text: (root.accountsOpen ? "▾ " : "▸ ") + "󰊤  " + root.t("gh.title") }
                    Label { width: parent.width; opacity: 0.65; font.pixelSize: Style.font.bodySmall; wrapMode: Text.Wrap; text: root.t("gh.summary") }
                  }
                  MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.accountsOpen = !root.accountsOpen
                  }
                }

                Label {
                  visible: root.accountsOpen
                  width: parent.width
                  wrapMode: Text.Wrap
                  elide: Text.ElideNone
                  font.pixelSize: Style.font.bodySmall
                  text: root.t(!root.github.gh ? "gh.missing" : (root.github.accounts.length ? "gh.note" : "gh.empty"))
                }

                Flow {
                  visible: root.accountsOpen && root.github.gh
                  width: parent.width
                  spacing: Style.space(6)
                  Repeater {
                    model: root.github.accounts
                    Pill {
                      required property var modelData
                      tint: root.blue
                      selected: modelData.active
                      label: (modelData.active ? "● " : "○ ") + modelData.login + (modelData.ok ? "" : "  ⚠")
                      say: root.t(!modelData.ok ? "gh.broken.say" : (modelData.active ? "gh.active.say" : "gh.use.say"))
                      onClicked: {
                        if (modelData.active || switchProc.running) return
                        switchProc.command = ["python3", root.cli, "account", "use", modelData.login]
                        switchProc.running = true
                      }
                    }
                  }
                  Pill { label: "+ " + root.t("gh.add"); say: root.t("gh.add.say"); onClicked: root.floating("\"$HOME/kitten/bin/kitten\" account add") }
                  Pill { tint: root.blue; label: root.t("gh.help"); say: root.t("gh.help.say"); onClicked: root.go("guide", "accounts") }
                }
              }
            }
          }

          Column {
            id: viewPage
            visible: root.tab === "view"
            width: pages.width
            spacing: Style.space(8)

            Header { text: root.t("view.bar") }

            Row {
              id: barIcons
              width: parent.width
              spacing: Style.space(8)
              Banner {
                width: (barIcons.width - barIcons.spacing) / 2
                tint: root.blue
                selected: root.shown("shark.bar")
                opacity: selected ? 1 : 0.55
                title: root.t("shark.title"); subtitle: root.t(selected ? "view.on" : "view.off"); say: root.t("ui.shark.bar.say")
                sprite: root.sharkSprite; colors: root.sharkColors; artPx: Style.space(3)
                onClicked: root.change(["toggle", "shark.bar"])
              }
              Banner {
                width: (barIcons.width - barIcons.spacing) / 2
                selected: root.shown("cat.bar")
                opacity: selected ? 1 : 0.55
                title: root.t("cat.title"); subtitle: root.t(selected ? "view.on" : "view.off")
                say: root.t(root.keys.catMenu ? "ui.cat.bar.say" : "ui.cat.bar.nokey")
                sprite: root.catSprite; colors: root.catColors
                onClicked: root.change(["toggle", "cat.bar"])
              }
            }

            Header { text: root.t("view.shark") }

            Grid {
              id: sharkTiles
              width: parent.width
              columns: 3
              spacing: Style.space(8)
              Repeater {
                model: [
                  { "key": "shark.limits", "icon": "󰓅" }, { "key": "shark.sessions", "icon": "󰆍" },
                  { "key": "shark.recent", "icon": "󰋚" }, { "key": "shark.stats", "icon": "󰎠" },
                  { "key": "shark.chart", "icon": "󰄨" }, { "key": "shark.today", "icon": "󰃭" }
                ]
                Toggle {
                  required property var modelData
                  width: (sharkTiles.width - sharkTiles.spacing * 2) / 3
                  tint: root.blue
                  key: modelData.key
                  icon: modelData.icon
                }
              }
            }

            Header { text: root.t("view.cat") }

            Row {
              id: catTiles
              width: parent.width
              spacing: Style.space(8)
              Repeater {
                model: [
                  { "key": "cat.windows", "icon": "󰕰" }, { "key": "cat.system", "icon": "󰒓" },
                  { "key": "cat.users", "icon": "󰀄" }, { "key": "cat.power", "icon": "󰌢" }
                ]
                Toggle {
                  required property var modelData
                  width: (catTiles.width - catTiles.spacing * 3) / 4
                  key: modelData.key
                  icon: modelData.icon
                }
              }
            }

            Header { text: root.t("keys.title") }

            Card {
              width: parent.width
              height: keyList.implicitHeight + Style.space(20)
              clickable: false

              Column {
                id: keyList
                x: Style.space(10)
                y: Style.space(10)
                width: parent.width - Style.space(20)
                spacing: Style.space(8)

                Repeater {
                  model: ["hubMenu", "hubTerm", "catMenu", "catTerm"]
                  Item {
                    id: keyRow
                    required property string modelData
                    readonly property string combo: root.keys[modelData] || ""
                    width: keyList.width
                    height: Style.space(22)

                    Label { anchors.verticalCenter: parent.verticalCenter; font.pixelSize: Style.font.bodySmall; text: root.t("keys." + keyRow.modelData) }

                    Row {
                      anchors.right: parent.right
                      anchors.verticalCenter: parent.verticalCenter
                      spacing: Style.space(4)
                      Repeater {
                        model: keyRow.combo ? keyRow.combo.split("+") : [root.t("keys.off")]
                        Rectangle {
                          required property string modelData
                          width: cap.implicitWidth + Style.space(12)
                          height: Style.space(20)
                          radius: Style.space(5)
                          color: Qt.alpha(root.ink, 0.08)
                          border.width: 1
                          border.color: Qt.alpha(root.ink, keyRow.combo ? 0.25 : 0.1)
                          Label { id: cap; anchors.centerIn: parent; text: parent.modelData; font.pixelSize: Style.font.bodySmall; opacity: keyRow.combo ? 1 : 0.5 }
                        }
                      }
                    }
                  }
                }

                Pill {
                  readonly property bool any: Object.keys(root.keys).length > 0
                  label: root.t(any ? "keys.remove" : "keys.add")
                  say: root.t(any ? "keys.remove.say" : "keys.add.say")
                  onClicked: root.change(any ? ["keys", "remove"] : ["keys"])
                }
              }
            }
          }

          Column {
            id: guidePage
            visible: root.tab === "guide"
            width: pages.width
            spacing: Style.space(8)

            Repeater {
              model: root.topics
              Card {
                id: topic
                required property var modelData
                readonly property bool expanded: root.openTopic === modelData.id
                width: guidePage.width
                height: topicBody.implicitHeight + Style.space(20)
                tint: modelData.id === "secrets" ? "#e6c08a" : root.pink
                clickable: false

                Column {
                  id: topicBody
                  x: Style.space(10)
                  y: Style.space(10)
                  width: parent.width - Style.space(20)
                  spacing: Style.space(6)

                  // Раскрывается по клику на заголовок.
                  Item {
                    width: parent.width
                    height: heading.implicitHeight

                    Column {
                      id: heading
                      width: parent.width
                      spacing: Style.space(2)
                      Label { width: parent.width; font.bold: true; color: topic.tint; text: (topic.expanded ? "▾ " : "▸ ") + topic.modelData.title }
                      Label { width: parent.width; opacity: 0.65; font.pixelSize: Style.font.bodySmall; wrapMode: Text.Wrap; text: topic.modelData.summary }
                    }

                    MouseArea {
                      anchors.fill: parent
                      cursorShape: Qt.PointingHandCursor
                      onClicked: root.openTopic = topic.expanded ? "" : topic.modelData.id
                    }
                  }

                  Repeater {
                    model: topic.expanded ? topic.modelData.points : []
                    Label {
                      required property string modelData
                      width: topicBody.width
                      wrapMode: Text.Wrap
                      elide: Text.ElideNone
                      font.pixelSize: Style.font.bodySmall
                      text: "•  " + modelData
                    }
                  }

                  Pill {
                    visible: topic.expanded
                    tint: topic.tint
                    label: root.t("ask"); say: root.t("ask.say")
                    onClicked: root.terminal([root.cli, "ask", topic.modelData.id])
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
