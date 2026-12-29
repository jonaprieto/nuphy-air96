import QtQuick
import Quickshell.Io
import Quickshell.Services.UPower

Item {
  id: root

  property var status: ({ usb: false, denied: false, metrics: false, layer: 0, latex: false, settings: null, typing: null })
  property var keymap: null
  readonly property var battery: UPower.devices.values.find(device => device.model.includes("Air96")) ?? null
  readonly property bool connected: battery !== null || status.usb
  readonly property real charge: battery ? battery.percentage : -1

  function send(command) {
    if (worker.running) worker.write(command + "\n")
  }
  function localPath(name) {
    return Qt.resolvedUrl(name).toString().replace(/^file:\/\//, "")
  }

  FileView {
    path: root.localPath("keymap.json")
    watchChanges: true
    onFileChanged: reload()
    onLoaded: root.keymap = JSON.parse(text())
  }
  Process {
    id: worker
    running: true
    stdinEnabled: true
    command: ["python3", "-B", root.localPath("nuphy.py")]
    stdout: SplitParser { onRead: line => root.status = JSON.parse(line) }
  }
}
