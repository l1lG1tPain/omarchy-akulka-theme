import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Ui
import qs.Commons as Commons

// Пиксельная акула кита: спрайт (с сезонным скином) берётся из ~/kit/scripts/brand.py.
// ЛКМ и кружок — меню (обзор, проекты, git), ПКМ — открыть хаб, СКМ — kit usage.
// Плывёт, пока хоть одна сессия работает; желтеет от 70% лимита, краснеет от 90%.
BarWidget {
  id: root
  moduleName: "akulka.kit"

  // Запасной спрайт, если кит не отдал свой.
  readonly property var fallback: [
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
  // Цвета акулы с обоев: сине-серая спина, кремовое брюхо. Дальше — по лимиту.
  readonly property var calm: ({
    "B": "#85a9c6", "D": "#5f7f9d", "L": "#b4cde0", "W": "#e6d3bf",
    "V": "#fbf1e6", "G": "#3f566e", "E": "#0d0c10"
  })
  // Цвета сезонной шапки.
  readonly property var season: ({ "R": "#dc2637", "r": "#961423", "H": "#f6f6f6" })
  readonly property var warm: ({
    "B": "#e0b062", "D": "#b4843f", "L": "#f4d49a", "W": "#f1dfc0",
    "V": "#fdf3e0", "G": "#7d5726", "E": "#0d0c10"
  })
  readonly property var hot: ({
    "B": "#cf5f66", "D": "#9b3d46", "L": "#eb949a", "W": "#f0cfc4",
    "V": "#fceae4", "G": "#66252d", "E": "#0d0c10"
  })
  // Маскот CatHub.
  readonly property var kitty: ({
    "C": "#c3b2a0", "c": "#7d6f63", "w": "#f7efe7", "e": "#1b1712",
    "n": "#e58fa8", "P": "#f27aa8", "p": "#b94a74"
  })
  property bool isCat: false
  property var sprite: fallback
  // По значку на каждый хаб; хабов нет — в панели пусто.
  property var hubs: []
  // "" — меню показывает главный хаб, иначе путь выбранного значком.
  property string picked: ""
  property string shownHub: ""
  property Item anchorButton: null
  property bool hovering: false
  signal swam(string path)
  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
  readonly property int columns: sprite[0].length
  readonly property var palette: paletteFor(alwaysBlue)
  function paletteFor(blue) {
    return Object.assign({}, season, kitty, blue ? calm : (worstLimit >= 90 ? hot : (worstLimit >= 70 ? warm : calm)))
  }

  property var sessions: []
  property var limits: []
  property bool listOpen: false
  property real now: Date.now()
  property var ui: ({})
  property var keys: ({})
  // Пока настройки не прочитаны, показываем всё.
  function shown(key) { return ui["shark." + key] !== false }
  // Имена, по которым Omarchy открывает меню хоткеем.
  readonly property bool opened: listOpen
  function open() { if (!listOpen) { pick(""); toggleList() } }
  // Скрытая акула появляется, только пока открыто меню.
  visible: (shown("bar") && hubs.length > 0) || listOpen

  // Окружение команд кита, чтобы они работали с выбранным хабом.
  readonly property var hubEnv: ({ "KIT_HOME": picked, "AKULKA_HUB": picked })

  function pick(path) {
    if (picked === path) return
    picked = path
    var hub = hubs.filter(function(h) { return h.path === (path || shownHub) })[0]
    if (hub) {
      kitBin = hub.bin
      isCat = hub.cat
      alwaysBlue = hub.blue
      sprite = hub.sprite.length ? hub.sprite : fallback
    }
    // Данные прежнего хаба не показываем.
    projects = []; days = []; today = ({}); fetched = ({}); loaded = false; notice = ""
    dashProc.running = false
    todayProc.running = false
    poll.running = false
  }

  // Клик по значку: тот же хаб закрывает меню, другой переключает его.
  function show(path, item) {
    var same = listOpen && anchorButton === item
    anchorButton = item
    if (same) return close()
    pick(path)
    if (listOpen) { refresh(); todayProc.running = true }
    else toggleList()
  }

  function resetText(l) {
    if (l.expired) return t("limit.expired")
    if (!l.resets) return ""
    var at = new Date(l.resets * 1000)
    var minutes = Math.max(0, Math.round((l.resets * 1000 - now) / 60000))
    var d = Math.floor(minutes / 1440), h = Math.floor(minutes % 1440 / 60), m = minutes % 60
    var left = d ? d + t("dur.d") + " " + h + t("dur.h") : (h ? h + t("dur.h") + " " : "") + m + t("dur.m")
    var day = at.toDateString() === new Date(now).toDateString() ? "" : t("weekday." + at.getDay()) + " "
    return t("limit.reset") + " " + day + Qt.formatTime(at, "HH:mm") + "  ·  " + t("limit.left") + " " + left
  }
  property bool muted: false
  // Главный хаб (его выбирает котёнок). У AkulkaHub акула всегда синяя.
  property string kitBin: Quickshell.env("HOME") + "/.local/bin/kit"
  property bool alwaysBlue: false
  property var projects: []
  property var days: []
  property var accounts: []
  property var today: ({})
  property bool loaded: false
  property string tab: "home"
  property string hint: ""
  property string notice: ""
  // "" — fetch не идёт, "*" — по всем проектам, иначе имя проекта.
  property string fetching: ""
  property var fetched: ({})
  readonly property string cli: Quickshell.env("HOME") + "/kitten/bin/kitten"
  readonly property color blue: "#85a9c6"
  readonly property color amber: "#e6c08a"
  readonly property color accent: isCat ? "#f27aa8" : blue
  // Последняя работа: самый свежий проект, у которого есть хоть какая-то дата.
  readonly property var recent: projects.length && projects[0].last ? projects[0] : null
  readonly property int behindCount: projects.filter(function(p) { return p.behind > 0 }).length
  readonly property real weekTokens: days.slice(-7).reduce(function(a, d) { return a + d.tokens }, 0)
  readonly property real todayTokens: days.length ? days[days.length - 1].tokens : 0
  readonly property real peakTokens: days.reduce(function(a, d) { return Math.max(a, d.tokens) }, 1)
  readonly property int worstLimit: limits.reduce(function(m, l) { return Math.max(m, l.percent) }, 0)
  readonly property bool working: sessions.some(function(s) { return s.state === "working" })
  readonly property bool waiting: sessions.some(function(s) { return s.state === "waiting" })
  readonly property bool finished: sessions.some(function(s) { return s.state === "done" })
  readonly property color badgeColor: waiting ? "#cf5f66" : (finished ? "#8cb89e" : "#85a9c6")
  readonly property string script: Qt.resolvedUrl("bin/akulka_sessions.py").toString().replace("file://", "")
  readonly property var stateNames: {
    var prefix = isCat ? "cat." : "state."
    return { "waiting": strings.t(prefix + "waiting"), "done": strings.t(prefix + "done"),
             "working": strings.t(prefix + "working"), "idle": strings.t(prefix + "idle") }
  }

  function close() { listOpen = false }
  function t(key) { return strings.t(key) }

  function toggleList() {
    listOpen = !listOpen
    hint = ""
    if (!listOpen) return
    notice = ""
    refresh()
    todayProc.running = true
    now = Date.now()
    // Свежие лимиты спрашивает штатная команда Omarchy; акула читает её файл.
    if (!usageProc.running) usageProc.running = true
  }

  function refresh() { if (!dashProc.running) dashProc.running = true }

  // Команды запускаются списком аргументов, без оболочки: имена проектов в неё не попадают.
  function terminal(args) {
    close()
    if (picked) args = ["env", "KIT_HOME=" + picked].concat(args)
    Quickshell.execDetached(["omarchy-launch-tui", "--app-id=org.omarchy.kit"].concat(args))
  }

  function openProject(name) { terminal([cli, "open", name]) }
  function openHub() { close(); launch([]) }

  function browse(url) {
    if (url.indexOf("https://github.com/") !== 0) return
    close()
    Quickshell.execDetached(["xdg-open", url])
  }

  function fetch(name) {
    if (fetchProc.running) return
    fetching = name || "*"
    notice = t("fetch.busy")
    fetchProc.command = ["python3", cli, "fetch"].concat(name ? [name] : []).concat(["--json"])
    fetchProc.running = true
  }

  function fetchText(r) {
    if (!r.ok) return t("fetch.err." + r.code)
    if (!r.upstream) return t("fetch.noupstream")
    return r.behind ? t("fetch.new") + " " + r.behind : t("fetch.none")
  }

  // Клик по кнопке аккаунта перебирает: как обычно → первый → второй → … → как обычно.
  function nextAccount(p) {
    if (bindProc.running) return
    var logins = [""].concat(accounts.map(function(a) { return a.login }))
    var next = logins[(logins.indexOf(p.account) + 1) % logins.length]
    bindProc.command = ["python3", cli, "account", "bind", p.name, next || "-"]
    bindProc.running = true
  }

  function ago(date) {
    if (!date) return t("ago.never")
    var parts = date.split("-")
    var now = new Date()
    var diff = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate())
      - new Date(parts[0], parts[1] - 1, parts[2])) / 86400000)
    if (diff <= 0) return t("ago.today")
    if (diff === 1) return t("ago.yesterday")
    return t("ago.days").replace("%1", diff)
  }

  function human(n) {
    return n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : (n >= 1e3 ? Math.round(n / 1e3) + "k" : String(n))
  }

  function gitLine(p) {
    if (!p.path) return t("git.nofolder")
    if (!p.git) return t("git.none")
    var parts = [p.branch]
    if (p.behind) parts.push("↓" + p.behind + " " + t("git.behind"))
    if (p.ahead) parts.push("↑" + p.ahead + " " + t("git.ahead"))
    if (p.dirty) parts.push(t("git.dirty") + " " + p.dirty)
    if (!p.upstream) parts.push(t("git.noupstream"))
    else if (!p.behind && !p.ahead && !p.dirty) parts.push(t("git.clean"))
    return parts.join("  ·  ")
  }

  function toggleSound() {
    muted = !muted
    Quickshell.execDetached(["python3", script, "mute"])
  }

  function jump(pid) {
    close()
    Quickshell.execDetached(["python3", script, "focus", String(pid)])
  }

  function tooltip(name) {
    var lines = (hubs.length > 1 ? [name] : []).concat([strings.t("tip.keys")])
    if (limits.length)
      lines.push(strings.t("tip.limit") + " " + limits.map(function(l) { return strings.t("limit." + l.label) + " " + l.percent + "%" }).join("  ·  "))
    return lines.join("\n")
  }

  Process {
    id: poll
    command: ["python3", root.script, "list"]
    environment: root.hubEnv
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          var data = JSON.parse(text)
          root.sessions = data.sessions
          root.limits = data.limits
          root.muted = data.muted
          root.kitBin = data.bin
          root.alwaysBlue = data.blue
          root.isCat = data.cat
          root.ui = data.ui
          // Значки перерисовываются, только когда список хабов изменился.
          if (JSON.stringify(data.hubs) !== JSON.stringify(root.hubs)) {
            root.anchorButton = null
            root.hubs = data.hubs
          }
          root.shownHub = root.picked ? root.shownHub : data.hub
          root.keys = data.keys
          if (data.sprite.length && JSON.stringify(data.sprite) !== JSON.stringify(root.sprite))
            root.sprite = data.sprite
        } catch (e) {
          console.warn("akulka.kit: не разобрал список сессий", e)
        }
      }
    }
  }

  Process {
    id: dashProc
    command: ["python3", root.cli, "repos", "--json"]
    environment: root.hubEnv
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          var data = JSON.parse(text)
          root.projects = data.projects
          root.days = data.days
          root.accounts = data.accounts.accounts
          root.loaded = true
        } catch (e) {
          console.warn("akulka.kit: проекты", e)
          root.notice = root.t("load.error")
        }
      }
    }
  }

  Process {
    id: fetchProc
    environment: root.hubEnv
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          var results = JSON.parse(text)
          var map = Object.assign({}, root.fetched)
          var failed = 0, fresh = 0
          results.forEach(function(r) {
            map[r.name] = r
            if (!r.ok) failed++
            else if (r.behind) fresh++
          })
          root.fetched = map
          if (results.length === 1)
            root.notice = results[0].name + ": " + root.fetchText(results[0])
          else
            root.notice = root.t("fetch.summary").replace("%1", results.length).replace("%2", fresh).replace("%3", failed)
        } catch (e) {
          console.warn("akulka.kit: fetch", e)
          root.notice = root.t("fetch.err.error")
        }
      }
    }
    onExited: { root.fetching = ""; root.refresh() }
  }

  Process {
    id: usageProc
    command: ["omarchy-agent-usage-update", "--limits-only", "claude"]
  }

  Timer { interval: 30000; running: root.listOpen; repeat: true; onTriggered: root.now = Date.now() }

  Process {
    id: bindProc
    environment: root.hubEnv
    onExited: root.refresh()
  }

  Process {
    id: todayProc
    command: ["python3", root.script, "today"]
    environment: root.hubEnv
    stdout: StdioCollector {
      onStreamFinished: { try { root.today = JSON.parse(text) } catch (e) { console.warn("akulka.kit: сводка", e) } }
    }
  }

  Timer {
    interval: 2000
    running: true
    repeat: true
    triggeredOnStart: true
    onTriggered: if (!poll.running) poll.running = true
  }

  readonly property var pixels: pixelsOf(sprite)
  function pixelsOf(sprite) {
    var out = []
    for (var y = 0; y < sprite.length; y++)
      for (var x = 0; x < sprite[y].length; x++)
        if (sprite[y][x] !== ".") out.push({ x: x, y: y, c: sprite[y][x] })
    return out
  }

  // Размер пикселя кратен физическим пикселям экрана, чтобы спрайт не мылился.
  readonly property real dpr: Screen.devicePixelRatio
  readonly property real unit: Math.max(1, Math.round(1.34 * dpr)) / dpr

  // Кадр взмаха хвоста: 0 — покой, ±1 — сдвиг хвоста на пиксель.
  property int wag: 0

  // Путь к хабу передаётся аргументом, без разбора оболочкой.
  function launch(args) {
    swam(picked || shownHub)
    Quickshell.execDetached(["omarchy-launch-tui", "--app-id=org.omarchy.kit", kitBin].concat(args))
  }

  function usage() {
    swam(picked || shownHub)
    var quoted = "'" + kitBin.replace(/'/g, "'\\''") + "'"
    Quickshell.execDetached(["omarchy-launch-floating-terminal-with-presentation", quoted + " usage"])
  }

  implicitWidth: visible ? layout.implicitWidth : 0
  implicitHeight: visible ? layout.implicitHeight : 0

  Timer {
    running: (root.hovering || root.working) && Style.duration(1) > 0
    interval: root.hovering ? 220 : 380
    repeat: true
    property int step: 0
    onTriggered: root.wag = [1, 0, -1, 0][step++ % 4]
    onRunningChanged: if (!running) { root.wag = 0; step = 0 }
  }

  Grid {
    id: layout
    columns: root.vertical ? 1 : root.hubs.length + 1

  Repeater {
    id: icons
    model: root.hubs

    WidgetButton {
      id: button
      required property var modelData
      readonly property var art: modelData.sprite.length ? modelData.sprite : root.fallback
      readonly property var colors: root.paletteFor(modelData.blue)
      readonly property int artColumns: art[0].length
      readonly property real artWidth: artColumns * root.unit
      onTooltipHoveredChanged: root.hovering = tooltipHovered
      bar: root.bar
      hasVisualContent: true
      labelVisible: false
      fixedWidth: root.vertical ? root.barSize : button.artWidth + Style.space(10)
      fixedHeight: root.vertical ? button.artWidth + Style.space(10) : root.barSize
      tooltipText: root.tooltip(modelData.name)
      onPressed: function(b) {
        if (b === Qt.RightButton) { root.pick(modelData.path); root.openHub() }
        else if (b === Qt.MiddleButton) { root.pick(modelData.path); root.close(); root.usage() }
        else root.show(modelData.path, button)
      }

      Item {
        id: shark
        width: button.artWidth
        height: button.art.length * root.unit
        x: Math.round((button.width - width) / 2 * root.dpr) / root.dpr + offset
        // Пока агент работает, акула покачивается на волне.
        y: Math.round((button.height - height) / 2 * root.dpr) / root.dpr + (root.working ? root.wag * root.unit : 0)
        scale: button.pressScale
        rotation: root.vertical ? 90 : 0
        property real offset: 0

        Repeater {
          model: root.pixelsOf(button.art)
          Rectangle {
            required property var modelData
            x: modelData.x * root.unit
            y: (modelData.y + (modelData.x >= button.artColumns - 4 ? root.wag : 0)) * root.unit
            width: root.unit
            height: root.unit
            color: button.colors[modelData.c]
            antialiasing: false
          }
        }

        Connections {
          target: root
          function onSwam(path) { if (path === button.modelData.path) swim.restart() }
        }

        // Рывок вперёд (морда слева) при клике.
        SequentialAnimation {
          id: swim
          NumberAnimation { target: shark; property: "offset"; to: -4; duration: Style.duration(110); easing.type: Easing.OutCubic }
          NumberAnimation { target: shark; property: "offset"; to: 0; duration: Style.duration(160); easing.type: Easing.OutCubic }
        }
      }
    }
  }

  // Кружок: сколько сессий kit запущено. Красный — ждут тебя, зелёный — доделали.
  // Клик открывает меню даже без сессий («+»).
  WidgetButton {
    id: badge
    bar: root.bar
    hasVisualContent: true
    labelVisible: false
    fixedWidth: root.vertical ? root.barSize : Style.space(20)
    fixedHeight: root.vertical ? Style.space(20) : root.barSize
    tooltipText: root.sessions.length
      ? root.sessions.map(function(s) { return s.project + " — " + root.stateNames[s.state] }).join("\n")
      : strings.t("badge.empty")
    onPressed: { root.anchorButton = badge; if (!root.listOpen) root.pick(""); root.toggleList() }

    Rectangle {
      anchors.centerIn: parent
      width: Style.space(16)
      height: width
      radius: width / 2
      color: root.badgeColor
      opacity: root.sessions.length ? 1 : 0.65
      scale: badge.pressScale

      Text {
        anchors.centerIn: parent
        textFormat: Text.PlainText
        text: root.sessions.length || "+"
        color: "#0d0c10"
        font.family: badge.fontFamily
        font.pixelSize: Style.space(10)
        font.bold: true
      }
    }
  }
  }

  // Строка текста меню: всегда простой текст.
  component Label: Text {
    textFormat: Text.PlainText
    elide: Text.ElideRight
    color: Commons.Color.popups.text
    font.family: badge.fontFamily
    font.pixelSize: Style.font.body
  }

  component Small: Label { font.pixelSize: Style.font.bodySmall }

  component Header: Label {
    opacity: 0.55
    font.bold: true
    topPadding: Style.space(4)
  }

  // Карточка с подсветкой: пока на неё наведён курсор, акула объясняет её в облачке.
  component Card: Rectangle {
    id: card
    property string say: ""
    property color tint: root.accent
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
    Small { id: pillText; anchors.centerIn: parent; text: pill.label }
  }

  // Кнопки проекта: открыть, обновления, GitHub и (если аккаунтов несколько) чей вход.
  component Actions: Flow {
    id: actions
    property var project: ({})
    property string openLabel: root.t("open")
    spacing: Style.space(6)
    Pill { label: actions.openLabel; say: root.t("open.say"); onClicked: root.openProject(actions.project.name) }
    Pill {
      visible: actions.project.git === true && actions.project.remote === true
      label: root.fetching === actions.project.name || root.fetching === "*" ? "…" : "󰓦 fetch"
      say: root.t("fetch.say")
      onClicked: root.fetch(actions.project.name)
    }
    Pill { visible: !!actions.project.web; label: "󰊤 GitHub"; say: root.t("web.say"); onClicked: root.browse(actions.project.web) }
    Pill {
      visible: root.accounts.length > 1 && actions.project.https === true && actions.project.path !== ""
      label: "󰀄 " + (actions.project.account || root.t("account.default"))
      say: root.t("account.say")
      onClicked: root.nextAccount(actions.project)
    }
  }

  component Stat: Card {
    id: stat
    property string value: ""
    property string label: ""
    height: Style.space(54)
    clickable: false
    Column {
      anchors.centerIn: parent
      width: parent.width - Style.space(6)
      Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: stat.value; color: stat.tint; font.bold: true; font.pixelSize: Style.font.heading }
      Small { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: stat.label; opacity: 0.7 }
    }
  }

  component SharkArt: Item {
    id: art
    property real px: 3
    width: root.columns * px
    height: root.sprite.length * px
    Repeater {
      model: root.pixels
      Rectangle {
        required property var modelData
        x: modelData.x * art.px
        y: modelData.y * art.px
        width: art.px
        height: art.px
        color: root.palette[modelData.c]
        antialiasing: false
      }
    }
  }

  // KeyboardPanel берёт клавиатуру при открытии, поэтому меню закрывается по Esc.
  KeyboardPanel {
    id: popup
    anchorItem: root.anchorButton || badge
    owner: root
    bar: root.bar
    open: root.listOpen
    contentWidth: popup.fittedContentWidth(Style.space(460))
    contentHeight: popup.fittedContentHeight(Style.space(620))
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

          Item {
            width: parent.width
            height: Style.space(70)

            SharkArt {
              id: mascot
              px: Style.space(3)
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
              color: Qt.tint(Commons.Color.popups.background, Qt.alpha(root.accent, 0.13))

              Small {
                anchors.fill: parent
                anchors.margins: Style.space(10)
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.Wrap
                maximumLineCount: 4
                text: root.hint || root.notice || root.t((root.isCat ? "cat.say." : "say.") + root.tab)
              }
            }
          }

          Row {
            id: tabs
            width: parent.width
            spacing: Style.space(6)
            Repeater {
              model: ["home", "projects"]
              Card {
                required property string modelData
                width: (tabs.width - tabs.spacing) / 2
                height: Style.space(28)
                radius: height / 2
                selected: root.tab === modelData
                onClicked: { root.tab = modelData; root.notice = ""; pages.contentY = 0 }
                Label {
                  anchors.centerIn: parent
                  font.bold: parent.selected
                  text: root.t("tab." + parent.modelData)
                    + (parent.modelData === "projects" && root.behindCount ? "  ↓" + root.behindCount : "")
                }
              }
            }
          }
        }

        Column {
          id: footer
          anchors.bottom: parent.bottom
          width: parent.width
          spacing: Style.space(6)

          Small {
            width: parent.width
            opacity: 0.55
            text: root.keys.hubMenu || root.keys.hubTerm
              ? "󰌌  " + [root.keys.hubMenu ? root.keys.hubMenu + " " + root.t("keys.menu") : "",
                         root.keys.hubTerm ? root.keys.hubTerm + " " + root.t("keys.term") : ""].filter(Boolean).join("  ·  ")
              : "󰌌  " + root.t("keys.none")
          }

          Row {
          spacing: Style.space(6)
          Pill { label: root.t("hub.open"); say: root.t("hub.open.say"); onClicked: root.openHub() }
          Pill {
            label: root.fetching === "*" ? root.t("fetch.busy") : "󰓦 " + root.t("fetch.all")
            say: root.t("fetch.say")
            onClicked: root.fetch("")
          }
          Pill { label: (root.muted ? "󰖁 " : "󰕾 ") + root.t(root.muted ? "sound.off" : "sound.on"); say: root.t("sound.say"); onClicked: root.toggleSound() }
          }
        }

        Flickable {
          id: pages
          anchors.top: top.bottom
          anchors.topMargin: Style.space(10)
          anchors.bottom: footer.top
          anchors.bottomMargin: Style.space(8)
          width: parent.width
          contentHeight: root.tab === "home" ? homePage.implicitHeight : projectsPage.implicitHeight
          clip: true
          boundsBehavior: Flickable.StopAtBounds

          Column {
            id: homePage
            visible: root.tab === "home"
            width: pages.width
            spacing: Style.space(8)

            Small { visible: !root.loaded; text: root.t("loading"); opacity: 0.6 }

            Header { visible: root.shown("limits"); text: root.t("limits") }

            Small {
              visible: root.shown("limits") && !root.limits.length
              width: parent.width
              wrapMode: Text.Wrap
              opacity: 0.6
              text: root.t("limits.none")
            }

            Repeater {
              model: root.shown("limits") ? root.limits : []
              Card {
                id: limit
                required property var modelData
                width: homePage.width
                height: limitBody.implicitHeight + Style.space(16)
                clickable: false
                tint: modelData.percent >= 90 ? "#cf5f66" : (modelData.percent >= 70 ? root.amber : root.accent)
                say: root.t("limit.say." + modelData.label)

                Column {
                  id: limitBody
                  x: Style.space(10)
                  y: Style.space(8)
                  width: parent.width - Style.space(20)
                  spacing: Style.space(5)
                  Item {
                    width: parent.width
                    height: limitName.implicitHeight
                    Label { id: limitName; font.bold: true; text: root.t("limit.title." + limit.modelData.label) }
                    Label { anchors.right: parent.right; font.bold: true; color: limit.tint; text: limit.modelData.percent + "%" }
                  }
                  Rectangle {
                    width: parent.width
                    height: Style.space(5)
                    radius: height / 2
                    color: Qt.alpha(limit.tint, 0.18)
                    Rectangle {
                      width: parent.width * Math.min(100, limit.modelData.percent) / 100
                      height: parent.height
                      radius: height / 2
                      color: limit.tint
                    }
                  }
                  Small { width: parent.width; opacity: 0.65; text: root.resetText(limit.modelData) }
                }
              }
            }

            Header { visible: root.shown("sessions") && root.sessions.length > 0; text: root.t("sessions") }

            Repeater {
              model: root.shown("sessions") ? root.sessions : []
              Card {
                id: row
                required property var modelData
                width: homePage.width
                height: Style.space(30)
                say: root.t("session.say")
                onClicked: root.jump(modelData.pid)

                Rectangle {
                  id: dot
                  x: Style.space(10)
                  anchors.verticalCenter: parent.verticalCenter
                  width: Style.space(8)
                  height: width
                  radius: width / 2
                  color: ({ "waiting": "#cf5f66", "done": "#8cb89e", "working": "#85a9c6", "idle": "#6c6c75" })[row.modelData.state]
                }

                Label {
                  anchors.left: dot.right
                  anchors.leftMargin: Style.space(8)
                  anchors.right: status.left
                  anchors.rightMargin: Style.space(8)
                  anchors.verticalCenter: parent.verticalCenter
                  text: row.modelData.project
                }

                Small {
                  id: status
                  anchors.right: parent.right
                  anchors.rightMargin: Style.space(10)
                  anchors.verticalCenter: parent.verticalCenter
                  text: root.stateNames[row.modelData.state]
                    + (row.modelData.minutes > 0 ? " · " + row.modelData.minutes + root.t("minutes") : "")
                  opacity: 0.6
                }
              }
            }

            Header { visible: root.shown("recent") && root.recent !== null; text: root.t("recent") }

            Card {
              visible: root.shown("recent") && root.recent !== null
              width: parent.width
              height: hero.implicitHeight + Style.space(24)
              selected: true
              clickable: false

              SharkArt { px: Style.space(4); anchors.right: parent.right; anchors.rightMargin: -Style.space(20); anchors.top: parent.top; anchors.topMargin: Style.space(6); opacity: 0.2 }

              Column {
                id: hero
                x: Style.space(12)
                y: Style.space(12)
                width: parent.width - Style.space(24)
                spacing: Style.space(6)
                Label { width: parent.width; font.bold: true; font.pixelSize: Style.font.heading; color: root.accent; text: root.recent ? root.recent.name : "" }
                Small { width: parent.width; opacity: 0.65; text: root.recent ? root.ago(root.recent.last) + "  ·  " + root.gitLine(root.recent) : "" }
                Small {
                  width: parent.width
                  wrapMode: Text.Wrap
                  maximumLineCount: 4
                  visible: text !== ""
                  text: root.recent ? (root.recent.log || root.recent.commit) : ""
                }
                Actions { width: parent.width; project: root.recent || ({}); openLabel: root.t("continue") }
              }
            }

            Row {
              id: stats
              visible: root.shown("stats") && root.loaded
              width: parent.width
              spacing: Style.space(8)
              readonly property real cell: (width - spacing * 2) / 3
              Stat { width: stats.cell; value: root.human(root.todayTokens); label: root.t("stat.today"); say: root.t("stat.tokens.say") }
              Stat { width: stats.cell; value: root.human(root.weekTokens); label: root.t("stat.week"); say: root.t("stat.tokens.say") }
              Stat { width: stats.cell; tint: root.behindCount ? root.amber : root.accent; value: String(root.behindCount); label: root.t("stat.behind"); say: root.t("stat.behind.say") }
            }

            Header { visible: root.shown("chart") && root.loaded; text: root.t("chart") }

            Row {
              id: chart
              visible: root.shown("chart") && root.loaded
              width: parent.width
              height: Style.space(64)
              spacing: Style.space(3)
              Repeater {
                model: root.days
                Item {
                  id: day
                  required property var modelData
                  required property int index
                  width: (chart.width - chart.spacing * 13) / 14
                  height: chart.height
                  Rectangle {
                    anchors.bottom: parent.bottom
                    width: parent.width
                    height: Math.max(2, parent.height * day.modelData.tokens / root.peakTokens)
                    radius: Style.space(3)
                    color: Qt.alpha(root.accent, dayHover.hovered ? 1 : (day.index === 13 ? 0.85 : 0.45))
                  }
                  HoverHandler {
                    id: dayHover
                    readonly property string say: day.modelData.date + ": " + root.human(day.modelData.tokens) + " " + root.t("tokens")
                    onHoveredChanged: {
                      if (hovered) root.hint = say
                      else if (root.hint === say) root.hint = ""
                    }
                  }
                }
              }
            }

            Header { visible: root.shown("today") && (root.today.projects || []).length > 0; text: root.t("today") }

            Repeater {
              model: root.shown("today") ? (root.today.projects || []) : []
              Column {
                id: entry
                required property var modelData
                width: homePage.width

                Small {
                  width: parent.width
                  font.bold: true
                  text: entry.modelData.project
                    + (entry.modelData.tokens ? "  ·  " + entry.modelData.tokens : "")
                    + (entry.modelData.count ? "  ·  " + root.t("entries") + " " + entry.modelData.count : "")
                }

                Small {
                  width: parent.width
                  visible: text !== ""
                  text: entry.modelData.last
                  opacity: 0.6
                  wrapMode: Text.Wrap
                  maximumLineCount: 2
                }
              }
            }
          }

          Column {
            id: projectsPage
            visible: root.tab === "projects"
            width: pages.width
            spacing: Style.space(8)

            Small { visible: !root.loaded; text: root.t("loading"); opacity: 0.6 }
            Small { visible: root.loaded && !root.projects.length; width: parent.width; wrapMode: Text.Wrap; text: root.t("empty"); opacity: 0.7 }

            Repeater {
              model: root.projects
              Card {
                id: item
                required property var modelData
                readonly property var result: root.fetched[modelData.name]
                width: projectsPage.width
                height: body.implicitHeight + Style.space(20)
                tint: modelData.behind > 0 ? root.amber : root.accent
                clickable: false
                say: modelData.desc
                opacity: modelData.path ? 1 : 0.6

                Column {
                  id: body
                  x: Style.space(10)
                  y: Style.space(10)
                  width: parent.width - Style.space(20)
                  spacing: Style.space(5)

                  Item {
                    width: parent.width
                    height: title.implicitHeight
                    Label { id: title; anchors.left: parent.left; anchors.right: when.left; anchors.rightMargin: Style.space(8); font.bold: true; text: item.modelData.name }
                    Small { id: when; anchors.right: parent.right; opacity: 0.55; text: root.ago(item.modelData.last) }
                  }
                  Small { width: parent.width; color: item.modelData.behind > 0 ? root.amber : Commons.Color.popups.text; opacity: 0.75; text: root.gitLine(item.modelData) }
                  Small {
                    width: parent.width
                    visible: text !== ""
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    opacity: 0.6
                    text: item.modelData.log || item.modelData.commit
                  }
                  Small {
                    width: parent.width
                    visible: item.result !== undefined && !item.result.ok
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    color: "#cf5f66"
                    text: item.result && !item.result.ok ? root.fetchText(item.result) : ""
                  }
                  Actions { width: parent.width; project: item.modelData }
                }
              }
            }
          }
        }
      }
    }
  }
}
