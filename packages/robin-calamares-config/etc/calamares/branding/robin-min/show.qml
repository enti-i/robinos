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
                width: 160
                height: 48
                radius: 24
                color: "#64e2c6"
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.16
            }
            Text {
                text: qsTr("ro.min")
                color: "#f7f9ff"
                font.pixelSize: 48
                font.bold: true
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.38
            }
            Text {
                text: qsTr("Ruhige Oberfläche für Tastatur und Touchpad")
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
            Text {
                text: qsTr("Obere Leiste, zentriertes Dock, Suche mit Super")
                color: "#f7f9ff"
                font.pixelSize: 28
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.26
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
            Text {
                text: qsTr("Gesten mit drei Fingern wechseln Arbeitsflächen und öffnen die Übersicht.")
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
            Text {
                text: qsTr("Snapshots mit Btrfs")
                color: "#f7f9ff"
                font.pixelSize: 32
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.3
            }
            Text {
                text: qsTr("Vor und nach Paketänderungen entsteht ein Snapshot. robin-rollback stellt ihn wieder her.")
                color: "#64e2c6"
                font.pixelSize: 18
                x: parent.width * 0.12
                y: parent.height * 0.5
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
        }
    }
}
