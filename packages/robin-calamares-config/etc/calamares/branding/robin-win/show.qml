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
            color: "#182542"
            Rectangle {
                width: 160
                height: 48
                radius: 12
                color: "#8fbaff"
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.16
            }
            Text {
                text: qsTr("ro.win")
                color: "#f7f9ff"
                font.pixelSize: 48
                font.bold: true
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.38
            }
            Text {
                text: qsTr("Taskleiste, Startmenü und Fensterzonen für Maus und Tastatur")
                color: "#8fbaff"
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
            color: "#182542"
            Text {
                text: qsTr("Fenster sauber anordnen")
                color: "#f7f9ff"
                font.pixelSize: 32
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.26
            }
            Text {
                text: qsTr("Ziehe ein Fenster an einen Rand oder nutze Super mit den Pfeiltasten für feste Zonen.")
                color: "#f7f9ff"
                font.pixelSize: 18
                x: parent.width * 0.12
                y: parent.height * 0.46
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
            color: "#182542"
            Text {
                text: qsTr("Lokale KI auf Wunsch")
                color: "#f7f9ff"
                font.pixelSize: 32
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.26
            }
            Text {
                text: qsTr("Der Assistent arbeitet nur auf diesem Rechner. Kritische Aktionen brauchen deine Bestätigung.")
                color: "#8fbaff"
                font.pixelSize: 18
                x: parent.width * 0.12
                y: parent.height * 0.48
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
        }
    }
}
