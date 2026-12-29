pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "jonaprieto.nuphy"
  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  readonly property var service: bar?.shell?.serviceFor(moduleName) ?? null
  readonly property var status: service?.status ?? null
  readonly property var keymap: service?.keymap ?? null
  readonly property bool usb: status?.usb ?? false
  readonly property int liveLayer: status?.layer ?? 0
  readonly property int viewLayer: pinned >= 0 ? pinned : liveLayer
  readonly property bool low: (service?.charge ?? -1) >= 0 && service.charge <= 0.15
  property int pinned: -1
  property bool opened: false

  readonly property var tapHold: [
    { id: 7, name: "term", values: [200, 225, 250, 275, 300] },
    { id: 27, name: "flow", values: [0, 100, 150, 200] },
    { id: 22, name: "permissive", values: [0, 1] },
    { id: 26, name: "chordal", values: [0, 1] }
  ]

  function close() { opened = false }
  function layerName(index) {
    return status?.latex && index === 7 ? "LaTeX" : keymap?.layers[index]?.name ?? ""
  }
  function number(value) { return Commons.I18n.formatNumber(value) }
  function percent(value) { return strings.t("percent").arg(number(value)) }
  function connection() {
    if (!service?.connected) return strings.t("disconnected")
    if (usb) return "USB"
    return strings.t("bluetooth").arg(percent(Math.round(service.charge * 100)))
  }
  function keyName(usage) {
    const index = keymap ? keymap.usage.indexOf(usage) : -1
    return index < 0 ? "?" : keymap.layers[0].labels[index][0]
  }
  function settingLabel(setting, value) {
    if (setting.values.length === 2) return strings.t(value ? "on" : "off")
    return value ? strings.t("ms").arg(number(value)) : strings.t("off")
  }
  function typingLines(typing) {
    if (!typing || (!typing.today_chars && !typing.week)) return [strings.t("typing.none")]
    const lines = []
    if (typing.now) lines.push(strings.t("typing.now").arg(number(typing.now)))
    if (typing.today) lines.push(strings.t("typing.today").arg(number(typing.today)).arg(percent(typing.today_corrected)))
    if (typing.week) lines.push(strings.t("typing.week").arg(number(typing.week)).arg(percent(typing.week_corrected)))
    if (typing.worst.length)
      lines.push(strings.t("typing.worst").arg(typing.worst.map(([usage, rate]) => keyName(usage) + " " + percent(rate)).join("   ")))
    return lines
  }

  onOpenedChanged: {
    pinned = -1
    service?.send(opened ? "open" : "close")
  }

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: "󰥻" + (root.usb && root.liveLayer !== 0 ? " " + root.layerName(root.liveLayer) : "")
    active: root.low
    dimmed: !root.service?.connected
    tooltipText: root.opened ? "" : "Air96: " + root.connection()
    onPressed: root.opened = !root.opened
  }

  component Label: Text {
    textFormat: Text.PlainText
    color: Commons.Color.popups.text
    font.family: Style.font.family
    font.pixelSize: Style.font.body
  }

  PopupCard {
    id: popup
    anchorItem: root
    bar: root.bar
    owner: root
    open: root.opened
    contentWidth: popup.fittedContentWidth(Style.space(860))
    contentHeight: popup.fittedContentHeight(column.implicitHeight)

    Column {
      id: column
      width: parent.width
      spacing: Style.space(10)

      Item {
        width: parent.width
        height: title.implicitHeight
        Label { id: title; text: "NuPhy Air96"; font.bold: true; font.pixelSize: Style.font.subtitle }
        Label { anchors.right: parent.right; anchors.verticalCenter: title.verticalCenter; text: root.connection() }
      }

      Flow {
        width: parent.width
        spacing: Style.space(4)
        Repeater {
          model: root.keymap?.layers ?? []
          Button {
            required property int index
            foreground: Commons.Color.popups.text
            text: root.layerName(index)
            selected: root.viewLayer === index
            onClicked: root.pinned = root.pinned === index ? -1 : index
          }
        }
      }

      Item {
        id: board
        readonly property real unit: width / 19
        width: parent.width
        height: unit * 6
        LayoutMirroring.enabled: false
        Repeater {
          model: root.keymap?.keys ?? []
          Rectangle {
            id: key
            required property var modelData
            required property int index
            readonly property var shown: root.keymap.layers[root.viewLayer]
            readonly property var texts: shown.labels[index]
            readonly property string light: root.status?.latex && root.viewLayer === 7 && shown.colours[index]
              ? root.keymap.pink : shown.colours[index]
            readonly property color tint: light !== "" && light !== "#34343a" ? light : Commons.Color.popups.text
            x: modelData.x * board.unit
            y: modelData.y * board.unit
            width: modelData.w * board.unit - Style.space(3)
            height: modelData.h * board.unit - Style.space(3)
            radius: Math.min(Style.cornerRadius, Style.space(6))
            color: Qt.alpha(tint, light === "" ? 0.03 : tint === Commons.Color.popups.text ? 0.08 : 0.3)
            border.width: 1
            border.color: Qt.alpha(tint, light === "" ? 0.1 : 0.45)
            Label {
              x: Style.space(3)
              y: Style.space(1)
              width: key.width - Style.space(6)
              elide: Text.ElideRight
              text: key.texts[2]
              opacity: 0.55
              font.pixelSize: Style.font.caption * 0.8
            }
            Column {
              anchors.centerIn: parent
              width: parent.width - Style.space(4)
              Label {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: key.texts[0]
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 6
                elide: Text.ElideRight
              }
              Label {
                visible: text !== ""
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: key.texts[1]
                opacity: 0.7
                font.pixelSize: Style.font.caption
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 6
                elide: Text.ElideRight
              }
            }
          }
        }
      }

      Flow {
        width: parent.width
        spacing: Style.space(14)
        Repeater {
          model: root.keymap?.layers[root.viewLayer].legend ?? []
          Row {
            id: entry
            required property var modelData
            spacing: Style.space(5)
            Rectangle {
              width: Style.space(9)
              height: width
              radius: Style.space(2)
              color: entry.modelData[0]
              anchors.verticalCenter: parent.verticalCenter
            }
            Label { text: entry.modelData[1]; font.pixelSize: Style.font.caption }
          }
        }
      }

      PanelSeparator { width: parent.width }

      Repeater {
        model: root.usb && root.status.settings ? root.tapHold : []
        Row {
          id: setting
          required property var modelData
          spacing: Style.space(4)
          Label {
            width: Style.space(150)
            anchors.verticalCenter: parent.verticalCenter
            text: strings.t("setting." + setting.modelData.name)
          }
          Repeater {
            model: setting.modelData.values
            Button {
              required property int modelData
              foreground: Commons.Color.popups.text
              text: root.settingLabel(setting.modelData, modelData)
              selected: root.status.settings?.[setting.modelData.id] === modelData
              onClicked: root.service.send("set " + setting.modelData.id + " " + modelData)
            }
          }
        }
      }
      Label { visible: !root.usb; text: strings.t("cable"); opacity: 0.7 }

      Repeater {
        model: root.status?.metrics ? root.typingLines(root.status.typing) : []
        Label { required property string modelData; text: modelData }
      }
      Row {
        visible: root.status?.denied ?? false
        spacing: Style.space(10)
        Label { anchors.verticalCenter: parent.verticalCenter; text: strings.t("denied") }
        Button {
          bordered: true
          foreground: Commons.Color.popups.text
          text: strings.t("copy")
          onClicked: Quickshell.clipboardText = "sudo install -m644 " + root.service.localPath("70-nuphy-air96.rules")
            + " /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger"
        }
      }
    }
  }
}
