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
            radius: 28
            color: "#442e42"
            Rectangle {
                width: 160
                height: 64
                radius: 32
                color: "#ffb991"
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.14
            }
            Text {
                text: qsTr("ro.gin")
                color: "#f7f9ff"
                font.pixelSize: 48
                font.bold: true
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.38
            }
            Text {
                text: qsTr("Große Karten und weiche Pillen für Touch und Tablet")
                color: "#ffb991"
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
            radius: 28
            color: "#442e42"
            Text {
                text: qsTr("Alles mit dem Finger erreichbar")
                color: "#f7f9ff"
                font.pixelSize: 32
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.26
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
            Text {
                text: qsTr("Die Statuspille öffnet Schnelleinstellungen. Das Shelf zeigt deine Apps mit großen Zielen.")
                color: "#f7f9ff"
                font.pixelSize: 18
                x: parent.width * 0.12
                y: parent.height * 0.48
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
        }
    }

    Slide {
        Rectangle {
            width: parent.width
            height: parent.height
            radius: 28
            color: "#442e42"
            Text {
                text: qsTr("Dynamische Farben")
                color: "#f7f9ff"
                font.pixelSize: 32
                font.bold: true
                x: parent.width * 0.12
                y: parent.height * 0.26
            }
            Text {
                text: qsTr("robin-tone liest die Farben des Wallpapers und stimmt die Oberfläche darauf ab.")
                color: "#ffb991"
                font.pixelSize: 18
                x: parent.width * 0.12
                y: parent.height * 0.48
                width: parent.width * 0.76
                wrapMode: Text.WordWrap
            }
        }
    }
}
