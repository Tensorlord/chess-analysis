// What the user draws on a board with the right mouse button, as on chess.com: a drag
// draws an arrow and a click marks a square, in a colour chosen by the key held. Drawing
// the same again removes it, and a left click removes everything.
//
// The dragging is that of the library's annotator. This module gives it the colours,
// the keys, the marked squares and the bent arrow of a knight's move.

import {Arrows} from "./vendor/cm-chessboard/src/extensions/arrows/Arrows.js"
import {
    ARROW_TYPE,
    RightClickAnnotator,
} from "./vendor/cm-chessboard/src/extensions/right-click-annotator/RightClickAnnotator.js"
import {Svg} from "./vendor/cm-chessboard/src/lib/Svg.js"

// A square marked in the colour; app.css gives it that colour.
const square = (colour) => ({class: `marker-annotation-${colour}`, slice: "markerSquare"})

// What the button draws alone and with each key. The names of the library's arrows do
// not say their colours here: app.css paints them.
const DRAWN = {
    plain: {arrowType: ARROW_TYPE.warning, circleType: square("red")},
    shift: {arrowType: ARROW_TYPE.success, circleType: square("green")},
    ctrl: {arrowType: ARROW_TYPE.danger, circleType: square("orange")},
    alt: {arrowType: ARROW_TYPE.info, circleType: square("blue")},
}

function heldKey(event) {
    // AltGr also reports Ctrl, so Alt is asked about first.
    if (event.altKey || event.getModifierState("AltGraph")) {
        return "alt"
    }
    if (event.ctrlKey || event.metaKey) {
        return "ctrl"
    }
    return event.shiftKey ? "shift" : "plain"
}

// The library's arrows, with that of a knight's move bent: two squares, then one.
class BentArrows extends Arrows {
    drawArrow(arrow) {
        super.drawArrow(arrow)
        const files = arrow.to.charCodeAt(0) - arrow.from.charCodeAt(0)
        const ranks = Number(arrow.to[1]) - Number(arrow.from[1])
        if (Math.abs(files * ranks) !== 2) {
            return
        }
        const view = this.chessboard.view
        const centre = (name) => {
            const {x, y} = view.squareToPoint(name)
            return {x: x + view.squareWidth / 2, y: y + view.squareHeight / 2}
        }
        const from = centre(arrow.from)
        const to = centre(arrow.to)
        const corner = Math.abs(files) === 2 ? {x: to.x, y: from.y} : {x: from.x, y: to.y}
        // The head stops short of the centre, as that of a straight arrow does.
        const gap = Math.min(view.squareWidth, view.squareHeight) / 2 * this.props.offsetTo
        const last = Math.hypot(to.x - corner.x, to.y - corner.y)
        const end = {
            x: to.x - (to.x - corner.x) / last * gap,
            y: to.y - (to.y - corner.y) / last * gap,
        }
        const straight = this.arrowGroup.lastChild.querySelector("line")
        const bent = Svg.addElement(straight.parentNode, "path", {
            d: `M ${from.x} ${from.y} L ${corner.x} ${corner.y} L ${end.x} ${end.y}`,
            class: "arrow-line",
            "marker-end": straight.getAttribute("marker-end"),
            "stroke-width": straight.getAttribute("stroke-width"),
        })
        straight.replaceWith(bent)
    }
}

class Annotator extends RightClickAnnotator {
    onMouseDown(event) {
        if (event.button === 0) {
            this.clear()
            return
        }
        super.onMouseDown(event)
        if (this.dragStart !== undefined) {
            this.dragStart.modifiers = heldKey(event)
        }
    }

    onMouseUp(event) {
        // Kept by the library after a drag, it would hide the preview of the next one
        // that ends on the same square.
        this.previewActiveTo = undefined
        super.onMouseUp(event)
    }

    // The library's two steps from the keys to what is drawn, for the keys as above.
    modifiersToColorKey(key) {
        return key
    }

    typesForColorKey(key) {
        return DRAWN[key]
    }

    // Only the squares that the user marked: others are marked for other reasons.
    removeOwnMarkers(name = undefined) {
        for (const {circleType} of Object.values(DRAWN)) {
            this.chessboard.removeMarkers(circleType, name)
        }
    }

    clear() {
        this.removeOwnArrows()
        this.removeOwnMarkers()
    }
}

// The extensions that a board needs for this, after its markers.
export const ANNOTATION_EXTENSIONS = [{class: BentArrows}, {class: Annotator}]

// Removes what the user has drawn on `board`.
export function clearAnnotations(board) {
    board.getExtension(Annotator).clear()
}
