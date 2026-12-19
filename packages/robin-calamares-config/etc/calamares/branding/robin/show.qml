// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function nextSlide() {
        presentation.goToNextSlide()
    }

    Timer {
        id: advanceTimer
        interval: 6000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: nextSlide()
    }

    Slide {
        Rectangle {
            width: parent.width
            height: parent.height
            radius: 24
            color: "#172c36"
            Rectangle {
                width: 120
                height: 72
                radius: 36
                color: "#64e2c6"
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.14
            }
            Text {
                text: qsTr("ro.bin")
                color: "#f7f9ff"
                font.pixelSize: 48
                font.bold: true
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.38
            }
            Text {
                text: qsTr("Arch-Linux mit eigenem Wayland-Compositor")
                color: "#64e2c6"
                font.pixelSize: 20
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.56
            }
        }
    }

    Slide {
        Rectangle {
            width: parent.width
            height: parent.height
            radius: 24
            color: "#172c36"
            Rectangle {
                width: 220
                height: 36
                radius: 18
                color: "#64e2c6"
                y: parent.height * 0.2
                x: parent.width * 0.12
            }
            Text {
                text: qsTr("Rust, Smithay und GTK4")
                color: "#f7f9ff"
                font.pixelSize: 32
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.36
            }
            Text {
                text: qsTr("Drei Editionen, ein Compositor: ro.min, ro.win und ro.gin.")
                color: "#f7f9ff"
                font.pixelSize: 18
                x: parent.width * 0.12
                y: parent.height * 0.52
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
        }
    }

    Slide {
        Rectangle {
            width: parent.width
            height: parent.height
            radius: 24
            color: "#172c36"
            Rectangle {
                width: 72
                height: 72
                radius: 20
                color: "#f7f9ff"
                y: parent.height * 0.2
                x: parent.width * 0.12
            }
            Text {
                text: qsTr("Btrfs-Snapshots und lokale KI")
                color: "#f7f9ff"
                font.pixelSize: 32
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.42
            }
            Text {
                text: qsTr("Snapshots schützen vor Fehlern. Der KI-Assistent läuft nur auf diesem Rechner.")
                color: "#64e2c6"
                font.pixelSize: 18
                x: parent.width * 0.12
                y: parent.height * 0.58
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
        }
    }
}
