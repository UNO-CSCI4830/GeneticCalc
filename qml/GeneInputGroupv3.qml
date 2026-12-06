import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Rectangle {
    id: group

    property string geneLabel: "Gene"
    property string geneLetter: "A"
    property string previousGeneLetter: ""   // "" for Gene A (nothing regulates it)
    property string nextGeneLetter: ""       // "" for the last gene
    property bool showInfoIcon: false
    property string infoText: ""             // tooltip shown when hovering the info icon
    property bool showRecombination: false
    property bool showRegulationArrow: false

    property bool showToggle: false        // show the on/off switch in the header
    property bool toggleAvailable: true    // false = switch itself is greyed out (when previous gene is off)
    property bool toggleChecked: false     // current on/off state, owned by root file
    signal toggleRequested(bool checked)   // when user flips switch

    // false = allele boxes / spinbox / dropdowns can't be interacted with
    property bool geneEnabled: true

    // Recombination is the distance to the NEXT gene, so it only matters
    // when that gene is also on
    property bool recombinationEnabled: true

    // Dominance and regulation belong to the gene, not to one parent, so the
    // root file owns them and keeps both parent columns in sync.
    property int dominanceIndex: 0          // 0 mendelian, 1 incomplete, 2 codominance
    signal dominanceRequested(int value)
    property int regulationIndex: 0         // 0 none, 1 activated by previous gene, 2 inhibited
    signal regulationRequested(int value)


    readonly property string genotype: {
        if (!geneEnabled)
            return ""
        return (allele1.currentIndex > 0 ? allele1.currentText : "")
             + (allele2.currentIndex > 0 ? allele2.currentText : "")
    }

    // Recombination percent (0-50) read by the root file when calculating
    readonly property int recombination: recombinationBox.value

    // reset to default state (dominance / regulation are reset by the root file)
    function reset() {
        allele1.currentIndex = 0
        allele2.currentIndex = 0
        recombinationBox.value = 50      // 50 = independent assortment
    }

    implicitHeight: content.implicitHeight + 20
    color: "#fafbfc"
    radius: 3
    border.color: "#e0e2e5"

    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 28      // fixed so both parent columns line up
            Text {
                text: group.geneLabel
                font.pixelSize: 13
                font.bold: true
                color: group.geneEnabled ? "#444444" : "#aaaaaa"
            }
            Text {
                id: infoIcon
                visible: group.showInfoIcon
                text: "\u24D8"
                font.pixelSize: 13
                color: "#9aa0a6"

                HoverHandler { id: infoHover }
                ToolTip.visible: infoHover.hovered && group.infoText !== ""
                ToolTip.delay: 300
                ToolTip.text: group.infoText
            }
            Item { Layout.fillWidth: true }
            Switch {
                id: geneSwitch
                visible: group.showToggle
                enabled: group.toggleAvailable
                padding: 0
                topPadding: 0
                bottomPadding: 0
                onToggled: group.toggleRequested(checked)
            }

            Binding {
                target: geneSwitch
                property: "checked"
                value: group.toggleChecked
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            ComboBox {
                id: allele1
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 32
                font.pixelSize: 13
                enabled: group.geneEnabled
                model: ["Allele 1", group.geneLetter.toUpperCase(), group.geneLetter.toLowerCase()]
            }
            ComboBox {
                id: allele2
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 32
                font.pixelSize: 13
                enabled: group.geneEnabled
                model: ["Allele 2", group.geneLetter.toUpperCase(), group.geneLetter.toLowerCase()]
            }
        }

        // Dominance: how the two alleles combine in the phenotype
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Text {
                Layout.preferredWidth: 96
                text: "Dominance:"
                font.pixelSize: 12
                color: group.geneEnabled ? "#555555" : "#aaaaaa"
            }
            ComboBox {
                id: dominanceBox
                Layout.fillWidth: true
                implicitHeight: 30
                font.pixelSize: 12
                enabled: group.geneEnabled
                model: ["Mendelian", "Incomplete", "Codominance"]
                onActivated: group.dominanceRequested(dominanceBox.currentIndex)
            }
            Binding {
                target: dominanceBox
                property: "currentIndex"
                value: group.dominanceIndex
            }
        }

        // Regulation: how the gene before this one controls whether it is expressed
        RowLayout {
            visible: group.showRegulationArrow
            Layout.fillWidth: true
            spacing: 6
            Text {
                Layout.preferredWidth: 96
                text: "Regulation:"
                font.pixelSize: 12
                color: group.geneEnabled ? "#555555" : "#aaaaaa"
            }
            ComboBox {
                id: regulationBox
                Layout.fillWidth: true
                implicitHeight: 30
                font.pixelSize: 12
                enabled: group.geneEnabled
                model: [
                    "None",
                    "\u2192 Activated by Gene " + group.previousGeneLetter,
                    "\u22A3 Inhibited by Gene " + group.previousGeneLetter
                ]
                onActivated: group.regulationRequested(regulationBox.currentIndex)
            }
            Binding {
                target: regulationBox
                property: "currentIndex"
                value: group.regulationIndex
            }
        }

        RowLayout {
            visible: group.showRecombination
            Layout.fillWidth: true
            spacing: 6
            Text {
                Layout.preferredWidth: 96
                text: group.nextGeneLetter !== ""
                      ? "Recomb. % to " + group.nextGeneLetter + ":"
                      : "Recomb. %:"
                font.pixelSize: 12
                color: group.geneEnabled && group.recombinationEnabled ? "#555555" : "#aaaaaa"
            }
            Item { Layout.fillWidth: true }
            SpinBox {
                id: recombinationBox
                from: 0
                to: 50
                value: 50
                editable: true
                implicitHeight: 30
                font.pixelSize: 12
                enabled: group.geneEnabled && group.recombinationEnabled
            }
        }
    }
}
