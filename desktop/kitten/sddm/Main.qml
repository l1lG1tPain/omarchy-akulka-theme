// Экран входа в стиле темы akulka: размытые обои, узор из акул, выбор пользователя и питание.
import QtQuick 2.0
import SddmComponents 2.0

Rectangle {
  id: root
  width: 640
  height: 480
  color: "#17161b"

  readonly property bool ru: Qt.locale().name.indexOf("ru") === 0
  property int userIndex: Math.max(0, userModel.lastIndex)
  property string currentUser: userModel.lastUser
  property bool loginFailed: false
  property int sessionIndex: {
    for (var i = 0; i < sessionModel.rowCount(); i++) {
      var name = (sessionModel.data(sessionModel.index(i, 0), Qt.DisplayRole) || "").toString()
      if (name.indexOf("uwsm") !== -1)
        return i
    }
    return sessionModel.lastIndex
  }

  function pick(index) {
    if (users.count < 1) return
    userIndex = (index + users.count) % users.count
    password.text = ""
    loginFailed = false
    password.forceActiveFocus()
  }

  Connections {
    target: sddm
    function onLoginFailed() {
      password.text = ""
      root.loginFailed = true
      password.forceActiveFocus()
    }
    function onLoginSucceeded() {
      root.loginFailed = false
    }
  }

  // Обои размыты заранее, при установке: на экране входа ничего не считается.
  Image {
    anchors.fill: parent
    source: "background.jpg"
    fillMode: Image.PreserveAspectCrop
  }

  // Узор из акул, как на экране блокировки.
  Image {
    anchors.fill: parent
    source: "shark-tile.png"
    fillMode: Image.Tile
    horizontalAlignment: Image.AlignHCenter
    verticalAlignment: Image.AlignVCenter
    opacity: 0.16
    smooth: false
  }

  MouseArea {
    anchors.fill: parent
    onClicked: password.forceActiveFocus()
  }

  component PowerButton: Rectangle {
    id: power
    property string label: ""
    signal pressed()
    width: powerText.implicitWidth + 40
    height: 42
    radius: 4
    color: powerArea.containsMouse ? "#4a2a30" : "#cc121115"
    border.width: 2
    border.color: powerArea.containsMouse ? "#c9646a" : "#6c6c75"

    Text {
      id: powerText
      anchors.centerIn: parent
      text: power.label
      color: powerArea.containsMouse ? "#f8ece2" : "#c8bcb8"
      font.family: "JetBrainsMono Nerd Font"
      font.pixelSize: 16
    }

    MouseArea {
      id: powerArea
      anchors.fill: parent
      hoverEnabled: true
      cursorShape: Qt.PointingHandCursor
      onClicked: power.pressed()
    }
  }

  Text {
    anchors.top: parent.top
    anchors.topMargin: root.height * 0.07
    anchors.horizontalCenter: parent.horizontalCenter
    text: "OmarchyKulka"
    color: "#f8ece2"
    style: Text.Raised
    styleColor: "#9b3d46"
    font.family: "JetBrainsMono Nerd Font"
    font.pixelSize: Math.max(28, Math.round(root.height * 0.058))
    font.bold: true
    font.letterSpacing: 2
  }

  Row {
    anchors.bottom: parent.bottom
    anchors.bottomMargin: root.height * 0.06
    anchors.horizontalCenter: parent.horizontalCenter
    spacing: 16

    PowerButton {
      visible: sddm.canPowerOff
      label: root.ru ? "\u23fb  Выключить" : "\u23fb  Shut down"
      onPressed: sddm.powerOff()
    }
    PowerButton {
      visible: sddm.canReboot
      label: root.ru ? "\u21bb  Перезагрузить" : "\u21bb  Restart"
      onPressed: sddm.reboot()
    }
  }

  Column {
    anchors.centerIn: parent
    spacing: 24

    Image {
      source: "logo.png"
      width: Math.min(sourceSize.width, 260, root.height * 0.3)
      height: sourceSize.width > 0 ? Math.round(width * sourceSize.height / sourceSize.width) : 0
      fillMode: Image.PreserveAspectFit
      anchors.horizontalCenter: parent.horizontalCenter
    }

    Flow {
      id: chips
      width: Math.min(root.width * 0.8, implicitRow)
      readonly property real implicitRow: {
        var total = 0
        for (var i = 0; i < children.length; i++)
          if (children[i].width > 0) total += children[i].width + spacing
        return Math.max(0, total - spacing)
      }
      spacing: 12
      anchors.horizontalCenter: parent.horizontalCenter

      Repeater {
        id: users
        model: userModel

        Rectangle {
          id: chip
          readonly property bool selected: index === root.userIndex
          width: label.implicitWidth + 36
          height: 40
          radius: 4
          color: selected ? "#4a2a30" : "#cc121115"
          border.width: 2
          border.color: selected ? "#c9646a" : "#6c6c75"

          Text {
            id: label
            anchors.centerIn: parent
            text: model.name
            color: chip.selected ? "#f8ece2" : "#c8bcb8"
            font.family: "JetBrainsMono Nerd Font"
            font.pixelSize: 18
          }

          Binding {
            target: root
            property: "currentUser"
            value: model.name
            when: chip.selected
          }

          MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: root.pick(index)
          }
        }
      }
    }

    Rectangle {
      width: 340
      height: 52
      radius: 4
      color: "#121115"
      border.width: 2
      border.color: root.loginFailed ? "#cf5f66" : "#e4d9d3"
      anchors.horizontalCenter: parent.horizontalCenter

      TextInput {
        id: password
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 20
        clip: true
        verticalAlignment: TextInput.AlignVCenter
        echoMode: TextInput.Password
        passwordCharacter: "•"
        font.family: "JetBrainsMono Nerd Font"
        font.pixelSize: 24
        font.letterSpacing: 5
        color: "#e4d9d3"
        focus: true

        onTextChanged: if (text.length) root.loginFailed = false

        Keys.onPressed: function(event) {
          if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter)
            sddm.login(root.currentUser, password.text, root.sessionIndex)
          else if (event.key === Qt.Key_Left || event.key === Qt.Key_Up || event.key === Qt.Key_Backtab)
            root.pick(root.userIndex - 1)
          else if (event.key === Qt.Key_Right || event.key === Qt.Key_Down || event.key === Qt.Key_Tab)
            root.pick(root.userIndex + 1)
          else
            return
          event.accepted = true
        }
      }
    }

    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      text: root.loginFailed
        ? (root.ru ? "Неверный пароль для " : "Wrong password for ") + root.currentUser
        : (root.ru ? "← → пользователь  ·  Enter войти" : "← → user  ·  Enter to log in")
      color: root.loginFailed ? "#cf5f66" : "#c8bcb8"
      font.family: "JetBrainsMono Nerd Font"
      font.pixelSize: 14
    }

    // Подсказка тому, кто застрял: здесь меню Кэт ещё недоступно.
    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      width: root.width * 0.9
      horizontalAlignment: Text.AlignHCenter
      wrapMode: Text.WordWrap
      lineHeight: 1.3
      text: root.ru
        ? "Не входит? Проверь раскладку и Caps Lock. Забыт пароль — обратись к администратору.\nЧёрный экран с «login:» — жми Ctrl+Alt+F1, F2, F3… до экрана входа."
        : "Cannot log in? Check the keyboard layout and Caps Lock. Forgot the password: ask the administrator.\nBlack screen with \"login:\": press Ctrl+Alt+F1, F2, F3… until this screen returns."
      color: "#c8bcb8"
      style: Text.Outline
      styleColor: "#121115"
      font.family: "JetBrainsMono Nerd Font"
      font.pixelSize: 13
    }
  }

  Component.onCompleted: password.forceActiveFocus()
}
