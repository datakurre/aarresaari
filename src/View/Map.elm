module View.Map exposing
    ( Board
    , Config
    , Flight
    , Layout
    , Rect
    , admireMs
    , artCover
    , boardFor
    , boardToPixel
    , borderZones
    , coinRevealMs
    , coinLayer
    , coinShowMs
    , convexHull
    , freeSpot
    , fromPixels
    , hitRadii
    , hitRadiiAt
    , hullDistance
    , islandArt
    , islandArtSize
    , landingSpot
    , layout
    , nodePoint
    , pixelToBoard
    , slotPositions
    , Stamp
    , stampFootprint
    , stampPerforation
    , stampSize
    , stampSlots
    , syncBoard
    , toPixels
    , view
    )

{-| SVG drawing of the treasure map, the only screen of the game, in the comic
art of `static/art/` (see its README).

The SVG fills the whole viewport. `layout` picks the map orientation (the
1000x700 drawing, or rotated a quarter turn on portrait screens) so the
drawing is as large as possible, and returns a viewBox with exactly the
viewport's aspect ratio, so the sea fills the screen edge to edge.

-}

import Dict
import Game exposing (Model, Move(..), Phase(..))
import Html exposing (Html)
import Html.Attributes
import Json.Decode as D
import Map exposing (Edge, Kind(..), Landmass, Map, Node, SpecialPlace(..), Transport(..))
import Stone exposing (Stone(..))
import Svg exposing (Svg, circle, g, line, polygon, svg, text)
import Svg.Attributes as A
import Svg.Events exposing (onClick, preventDefaultOn)
import Svg.Lazy



-- LAYOUT


{-| A rectangle (CSS pixels or drawing units).
-}
type alias Rect =
    { x : Float, y : Float, w : Float, h : Float }


{-| How the map sits in the viewport.

  - `rotated`: the drawing is turned a quarter turn (portrait screens).
  - `scale`: CSS pixels per drawing unit.
  - `viewBox`: the visible area in drawing units (the whole viewport).
  - `artDir`: the theme's art folder, relative to `art/` (`""` for the
    pirate art, `"../themes/moon/"` for the moon).

-}
type alias Layout =
    { rotated : Bool
    , scale : Float
    , viewBox : Rect
    , width : Float
    , height : Float
    , artDir : String
    , phone : Bool
    , reserve : { left : Float, top : Float, right : Float, bottom : Float }
    , stretchX : Float
    , stretchY : Float
    }


{-| Lay out the map in a `width` x `height` viewport.

On a phone (shorter side at most 600px) the frame is drawn as a thin edge
(`phoneFrameScale`) and the coin slots and the purse move off the band into
the sea strips beyond the drawing's long ends (there is spare sea there on
any phone-shaped screen), so the drawing grows as large as the short side
allows. `reserve` is the band kept free from each screen edge (drawing
units) for the frame and the coin slots: free-spot searches (the die, the
compass) stay inside it. On a phone only the slot strip (the right one on a
landscape screen, the top one on a portrait screen) is reserved, so the die
still finds clean sea in the other strip.

-}
layout : Float -> Float -> Layout
layout width height =
    let
        phone =
            min width height <= 600

        fit rotated =
            let
                ( mw, mh ) =
                    if rotated then
                        ( Map.height, Map.width )

                    else
                        ( Map.width, Map.height )

                -- keep the drawing clear of the frame's coin band and ink rule;
                -- on a phone only the thin frame edge on the short axis, and a
                -- slot strip beyond the drawing's long ends
                ( marginX, marginY ) =
                    if not phone then
                        ( frameMargin, frameMargin )

                    else if rotated then
                        ( phoneFrameMargin, phoneSlotStrip )

                    else
                        ( phoneSlotStrip, phoneFrameMargin )

                s =
                    max 0.01 (min (width / (mw + 2 * marginX)) (height / (mh + 2 * marginY)))

                -- stretch the board (not the art) into the screen's spare
                -- length, so a wide or tall screen is filled; the graph and the
                -- game stay the same, so a rotation keeps the same map
                stretch board room =
                    clamp 1 maxStretch (room / board)

                fx =
                    stretch mw (width / s - 2 * marginX)

                fy =
                    stretch mh (height / s - 2 * marginY)

                spareX =
                    (width / s - mw * fx) / 2

                spareY =
                    (height / s - mh * fy) / 2
            in
            { rotated = rotated
            , scale = s
            , viewBox =
                { x = -spareX
                , y = -spareY
                , w = width / s
                , h = height / s
                }
            , width = width
            , height = height
            , artDir = ""
            , stretchX = fx
            , stretchY = fy
            , phone = phone
            , reserve =
                if not phone then
                    { left = frameMargin, top = frameMargin, right = frameMargin, bottom = frameMargin }

                else if rotated then
                    { left = phoneFrameMargin, top = spareY, right = phoneFrameMargin, bottom = phoneFrameMargin }

                else
                    { left = phoneFrameMargin, top = phoneFrameMargin, right = spareX, bottom = phoneFrameMargin }
            }

        upright =
            fit False

        turned =
            fit True
    in
    if turned.scale > upright.scale + 0.001 then
        turned

    else
        upright


{-| Drawing units kept free around the map for the frame (its coin band is 33
units and its ink rule ends at 39.5).
-}
frameMargin : Float
frameMargin =
    40


{-| On phones the frame image is drawn at this scale, so its band, ink rule
and corners shrink to a thin edge (the same factor for every theme's
frame.svg, so they all stay aligned).
-}
phoneFrameScale : Float
phoneFrameScale =
    0.5


{-| Drawing units kept free around the map for the thin phone frame (its ink
rule ends at 39.5 x `phoneFrameScale`).
-}
phoneFrameMargin : Float
phoneFrameMargin =
    20


{-| The least sea (drawing units) kept beyond each long end of the drawing on
a phone for the coin slots and the purse (phone-shaped screens have far more).
-}
phoneSlotStrip : Float
phoneSlotStrip =
    90


{-| Centre line of the frame's coin band, in drawing units from the edge.
-}
bandCentre : Float
bandCentre =
    19


{-| A drawing point in viewport pixels.
-}
toPixels : Layout -> ( Float, Float ) -> ( Float, Float )
toPixels lay ( x, y ) =
    ( (x - lay.viewBox.x) * lay.scale, (y - lay.viewBox.y) * lay.scale )


{-| How far the board may be stretched along either axis to fill the screen.
-}
maxStretch : Float
maxStretch =
    1.5


{-| A viewport pixel back in drawing units.
-}
fromPixels : Layout -> ( Float, Float ) -> ( Float, Float )
fromPixels lay ( x, y ) =
    ( x / lay.scale + lay.viewBox.x, y / lay.scale + lay.viewBox.y )


{-| A screen pixel as a point of the board itself (undoing the layout's
turn and stretch), so it can be found again in any other layout.
-}
pixelToBoard : Layout -> ( Float, Float ) -> ( Float, Float )
pixelToBoard lay pixel =
    let
        ( ux, uy ) =
            fromPixels lay pixel

        ( px, py ) =
            ( ux / lay.stretchX, uy / lay.stretchY )
    in
    if lay.rotated then
        ( py, Map.height - px )

    else
        ( px, py )


{-| A point of the board in screen pixels for a layout.
-}
boardToPixel : Layout -> ( Float, Float ) -> ( Float, Float )
boardToPixel lay point =
    toPixels lay (project lay point)


{-| The board's size in drawing units (turned and stretched to the screen).
-}
boardSize : Layout -> ( Float, Float )
boardSize lay =
    if lay.rotated then
        ( Map.height * lay.stretchX, Map.width * lay.stretchY )

    else
        ( Map.width * lay.stretchX, Map.height * lay.stretchY )


project : Layout -> ( Float, Float ) -> ( Float, Float )
project lay ( x, y ) =
    let
        ( px, py ) =
            if lay.rotated then
                ( Map.height - y, x )

            else
                ( x, y )
    in
    ( px * lay.stretchX, py * lay.stretchY )


{-| Where a node is drawn, in drawing units.
-}
nodePoint : Layout -> Map -> Int -> Maybe ( Float, Float )
nodePoint lay map id =
    Map.getNode id map |> Maybe.map (nodeXY lay)


nodeXY : Layout -> Node -> ( Float, Float )
nodeXY lay n =
    project lay ( n.x, n.y )



-- BOARD (STATIC GEOMETRY)


{-| The board's static geometry for one layout and one map, worked out once
(`boardFor`) when either changes instead of on every view: the layout, the
map it was made for, and each landmass's hull (drawing units, by landmass
id) with its SVG point list. The app keeps it in its model, so its reference
stays the same from one view to the next and the lazy board layers in `view`
are skipped while, for example, the die is dragged.
-}
type alias Board =
    { layout : Layout
    , map : Map
    , hulls : Dict.Dict Int (List ( Float, Float ))
    , hullPoints : Dict.Dict Int String
    , coasts : Dict.Dict Int (List ( Float, Float ))
    , coastPoints : Dict.Dict Int String
    , clipPoints : Dict.Dict Int String
    }


{-| The board geometry for a layout and a map.
-}
boardFor : Layout -> Map -> Board
boardFor lay map =
    let
        hulls =
            map.landmasses
                |> List.map
                    (\lm ->
                        ( lm.id
                        , lm.nodeIds
                            |> List.filterMap (\id -> Map.getNode id map)
                            |> List.map (nodeXY lay)
                            |> convexHull
                        )
                    )
                |> Dict.fromList

        coasts =
            Dict.map organicCoast hulls
    in
    { layout = lay
    , map = map
    , hulls = hulls
    , hullPoints = Dict.map (\_ hull -> pointList hull) hulls
    , coasts = coasts
    , coastPoints = Dict.map (\_ coast -> pointList coast) coasts
    , clipPoints = Dict.map (\_ coast -> pointList (offsetOutward (24 * map.scale) coast)) coasts
    }


{-| Turn a straight-sided convex hull into a gently scalloped cartographic
coastline. Hull vertices stay pinned (`sin(pi * t) = 0` at endpoints) and edge
midpoints swell slightly outward in deterministic coves and headlands so every
node remains safely on land.
-}
organicCoast : Int -> List ( Float, Float ) -> List ( Float, Float )
organicCoast seed hull =
    if List.length hull < 3 then
        hull

    else
        let
            pairs =
                List.map2 Tuple.pair hull (List.drop 1 hull ++ List.take 1 hull)

            signedArea2 =
                List.foldl (\( ( ax, ay ), ( bx, by ) ) acc -> acc + (ax * by - bx * ay)) 0 pairs

            -- Outward normal sign for edge (dx, dy): (dy, -dx) when CCW (area > 0)
            outSign =
                if signedArea2 >= 0 then
                    1

                else
                    -1

            subdivide idx ( ( ax, ay ), ( bx, by ) ) =
                let
                    dx =
                        bx - ax

                    dy =
                        by - ay

                    len =
                        sqrt (dx * dx + dy * dy)
                in
                if len < 26 then
                    [ ( ax, ay ) ]

                else
                    let
                        nx =
                            outSign * dy / len

                        ny =
                            outSign * -dx / len

                        steps =
                            clamp 3 14 (round (len / 24))

                        amp =
                            min 6.5 (len * 0.04)

                        f1 =
                            toFloat (2 + modBy 3 (abs (seed * 7 + idx * 5)))

                        f2 =
                            f1 + 1.5

                        p1 =
                            toFloat (modBy 628 (abs (seed * 131 + idx * 47))) / 100

                        p2 =
                            toFloat (modBy 628 (abs (seed * 53 + idx * 97))) / 100

                        pointAt k =
                            let
                                t =
                                    toFloat k / toFloat steps

                                env =
                                    sin (pi * t)

                                wave =
                                    amp
                                        * env
                                        * (0.55 * sin (pi * t * f1 + p1)
                                            + 0.35 * cos (pi * t * f2 + p2)
                                            + 0.2
                                          )
                            in
                            ( ax + dx * t + nx * wave
                            , ay + dy * t + ny * wave
                            )
                    in
                    ( ax, ay ) :: List.map pointAt (List.range 1 (steps - 1))
        in
        List.indexedMap subdivide pairs |> List.concat


{-| Offset a polygon outward along vertex-averaged edge normals (clamped miter),
falling back to `padHull` for 1–2 point landmasses.
-}
offsetOutward : Float -> List ( Float, Float ) -> List ( Float, Float )
offsetOutward r pts =
    let
        n =
            List.length pts
    in
    if n < 3 then
        padHull r pts

    else
        let
            pairs =
                List.map2 Tuple.pair pts (List.drop 1 pts ++ List.take 1 pts)

            signedArea2 =
                List.foldl (\( ( ax, ay ), ( bx, by ) ) acc -> acc + (ax * by - bx * ay)) 0 pairs

            outSign =
                if signedArea2 >= 0 then
                    1

                else
                    -1

            edgeNormal ( ( ax, ay ), ( bx, by ) ) =
                let
                    dx =
                        bx - ax

                    dy =
                        by - ay

                    len =
                        max 0.001 (sqrt (dx * dx + dy * dy))
                in
                ( outSign * dy / len, outSign * -dx / len )

            normals =
                List.map edgeNormal pairs

            prevNormals =
                List.drop (n - 1) normals ++ List.take (n - 1) normals

            shift p ( n1x, n1y ) ( n2x, n2y ) =
                let
                    mx =
                        n1x + n2x

                    my =
                        n1y + n2y

                    mlen =
                        sqrt (mx * mx + my * my)

                    ( ux, uy ) =
                        if mlen < 0.001 then
                            ( n2x, n2y )

                        else
                            ( mx / mlen, my / mlen )

                    dot =
                        ux * n2x + uy * n2y

                    scale =
                        if dot > 0.5 then
                            min 1.6 (1 / dot)

                        else
                            1.6
                in
                ( Tuple.first p + ux * r * scale, Tuple.second p + uy * r * scale )
        in
        List.map3 shift pts prevNormals normals


{-| `old` if it was made for this layout and map, else a fresh `boardFor`.
(Elm's `==` returns at once for the same map value, so the check is cheap.)
-}
syncBoard : Layout -> Map -> Board -> Board
syncBoard lay map old =
    if old.layout == lay && old.map == map then
        old

    else
        boardFor lay map


{-| An SVG `points` list: "x,y x,y ...".
-}
pointList : List ( Float, Float ) -> String
pointList pts =
    pts
        |> List.map (\( x, y ) -> num x ++ "," ++ num y)
        |> String.join " "


{-| A free open spot (drawing units) for something `radius` pixels in size:
at least that far (plus a margin) from every node, route, island shore and
point in `avoid`, inside the board (clear of the frame band), as close as
possible to the `prefer` point (pixels). Falls back to the roomiest spot when
nothing is free enough.
-}
freeSpot : Layout -> Map -> List ( Float, Float ) -> Float -> ( Float, Float ) -> ( Float, Float )
freeSpot lay map avoid radius prefer =
    let
        geo =
            phoneGeometry lay

        dockPx =
            geo.dock * lay.scale

        ( prefX, prefY ) =
            prefer
    in
    -- on a phone the resting die (wanted bottom left, within thumb reach)
    -- has a dock of its own: the bottom-left corner of the slot strip, off
    -- the drawing and kept free of slots
    if lay.phone && prefX <= dockPx && prefY >= lay.height - dockPx then
        -- (14px further in: the tilted cube is drawn wider than its box)
        ( lay.viewBox.x + geo.dock / 2 + 14 / lay.scale, lay.viewBox.y + lay.viewBox.h - geo.dock / 2 - 14 / lay.scale )

    else
        landingSpot lay map avoid radius prefer 0


{-| Like `freeSpot`, but a `seed` picks among the few best free spots near
`prefer` (deterministic per seed), so repeated throws land in varied but
natural places.
-}
landingSpot : Layout -> Map -> List ( Float, Float ) -> Float -> ( Float, Float ) -> Int -> ( Float, Float )
landingSpot lay map avoid radius ( prefX, prefY ) seed =
    let
        stepPx =
            24

        -- keep off the viewport edge, the frame and the coin slots
        edge side =
            -- at least 20px: the die keeps clear of the mute button
            radius + 12 + max 20 (side * lay.scale)

        ( edgeL, edgeR ) =
            ( edge lay.reserve.left, edge lay.reserve.right )

        ( edgeT, edgeB ) =
            ( edge lay.reserve.top, edge lay.reserve.bottom )

        -- on a phone the purse sits in an unreserved corner of the sea
        purse =
            if lay.phone then
                let
                    geo =
                        phoneGeometry lay
                in
                [ ( geo.pileX - toFloat (geo.pileCols - 1) * pileColumnGap / 2, geo.pileY - 30 ) ]

            else
                []

        need =
            (radius + 14) / lay.scale

        points =
            List.map (nodeXY lay) (Map.nodeList map) ++ avoid ++ purse

        segments =
            map.edges
                |> List.filterMap
                    (\e ->
                        Maybe.map2 (\a b -> ( nodeXY lay a, nodeXY lay b ))
                            (Map.getNode e.from map)
                            (Map.getNode e.to map)
                    )

        -- the island outlines; the drawn sand reaches 39 units beyond them
        hulls =
            List.map
                (\lm ->
                    lm.nodeIds
                        |> List.filterMap (\id -> Map.getNode id map |> Maybe.map (nodeXY lay))
                        |> convexHull
                )
                map.landmasses

        columns =
            List.range 0 (floor ((lay.width - edgeL - edgeR) / stepPx))

        rows =
            List.range 0 (floor ((lay.height - edgeT - edgeB) / stepPx))

        candidates =
            List.concatMap
                (\c ->
                    List.map
                        (\r ->
                            let
                                px =
                                    edgeL + toFloat c * stepPx

                                py =
                                    edgeT + toFloat r * stepPx

                                u =
                                    ( lay.viewBox.x + px / lay.scale, lay.viewBox.y + py / lay.scale )
                            in
                            { unit = u
                            , clearance = clearanceOf u
                            , corner = sqrt ((px - prefX) ^ 2 + (py - prefY) ^ 2)
                            }
                        )
                        rows
                )
                columns

        clearanceOf p =
            (List.map (\( px, py ) -> sqrt ((px - Tuple.first p) ^ 2 + (py - Tuple.second p) ^ 2)) points
                ++ List.map (\( a, b ) -> segmentDistance a b p) segments
                ++ List.map (\hull -> max 0 (hullDistance hull p - 39)) hulls
            )
                |> List.minimum
                |> Maybe.withDefault 1.0e9

        -- the best few spots that are clear by `share` of the full need
        roomyAt share =
            List.filter (\c -> c.clearance >= need * share) candidates |> List.sortBy .corner |> List.take 4

        -- on a crowded (small) screen relax the margin step by step, but
        -- only ever pick open sea (positive clearance from land and routes)
        roomy =
            [ 0.8, 0.6, 0.45, 0.3 ]
                |> List.map roomyAt
                |> List.filter (not << List.isEmpty)
                |> List.head
                |> Maybe.withDefault []
    in
    case List.drop (modBy (max 1 (List.length roomy)) seed) roomy of
        best :: _ ->
            best.unit

        [] ->
            candidates
                |> List.sortBy (\c -> -c.clearance)
                |> List.head
                |> Maybe.map .unit
                |> Maybe.withDefault ( lay.viewBox.x + lay.viewBox.w / 2, lay.viewBox.y + lay.viewBox.h / 2 )


{-| Distance from a point to a line segment.
-}
segmentDistance : ( Float, Float ) -> ( Float, Float ) -> ( Float, Float ) -> Float
segmentDistance ( ax, ay ) ( bx, by ) ( x, y ) =
    let
        dx =
            bx - ax

        dy =
            by - ay

        t =
            clamp 0 1 (((x - ax) * dx + (y - ay) * dy) / max 1.0e-9 (dx * dx + dy * dy))
    in
    sqrt ((ax + t * dx - x) ^ 2 + (ay + t * dy - y) ^ 2)



-- GEOMETRY


{-| Distance from a point to a convex polygon (0 inside it).
-}
hullDistance : List ( Float, Float ) -> ( Float, Float ) -> Float
hullDistance hull ( x, y ) =
    let
        edges =
            List.map2 Tuple.pair hull (List.drop 1 hull ++ List.take 1 hull)

        cross ( ( ax, ay ), ( bx, by ) ) =
            (bx - ax) * (y - ay) - (by - ay) * (x - ax)

        segment ( ( ax, ay ), ( bx, by ) ) =
            let
                dx =
                    bx - ax

                dy =
                    by - ay

                t =
                    clamp 0 1 (((x - ax) * dx + (y - ay) * dy) / max 1.0e-9 (dx * dx + dy * dy))
            in
            sqrt ((ax + t * dx - x) ^ 2 + (ay + t * dy - y) ^ 2)

        inside =
            List.length hull >= 3 && (List.all (\e -> cross e >= 0) edges || List.all (\e -> cross e <= 0) edges)
    in
    if inside then
        0

    else
        List.map segment edges |> List.minimum |> Maybe.withDefault 1.0e9


{-| Convex hull (Andrew's monotone chain) of a set of points.
-}
convexHull : List ( Float, Float ) -> List ( Float, Float )
convexHull points =
    let
        sorted =
            List.sort points |> dedupe

        cross ( ax, ay ) ( bx, by ) ( cx, cy ) =
            (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

        -- Builds a half hull; the accumulator is kept newest first.
        build pts =
            List.foldl
                (\p acc ->
                    let
                        trim stack =
                            case stack of
                                b :: a :: rest ->
                                    if cross a b p <= 0 then
                                        trim (a :: rest)

                                    else
                                        stack

                                _ ->
                                    stack
                    in
                    p :: trim acc
                )
                []
                pts
    in
    if List.length sorted < 3 then
        sorted

    else
        let
            lower =
                build sorted |> List.drop 1

            upper =
                build (List.reverse sorted) |> List.drop 1
        in
        List.reverse lower ++ List.reverse upper


dedupe : List ( Float, Float ) -> List ( Float, Float )
dedupe pts =
    case pts of
        a :: b :: rest ->
            if a == b then
                dedupe (b :: rest)

            else
                a :: dedupe (b :: rest)

        _ ->
            pts


{-| Hit radius for each tappable point: half the distance to the nearest
other tappable point, clamped to 30..60 drawing units, so neighbouring
targets do not steal each other's taps.
-}
hitRadii : List ( Float, Float ) -> List Float
hitRadii =
    hitRadiiAt 1


{-| `hitRadii` at a map scale `k`: the clamp grows to 30k..60k, as the
pieces do.
-}
hitRadiiAt : Float -> List ( Float, Float ) -> List Float
hitRadiiAt k points =
    List.map
        (\( x, y ) ->
            points
                |> List.filter (\p -> p /= ( x, y ))
                |> List.map (\( px, py ) -> sqrt ((px - x) ^ 2 + (py - y) ^ 2) / 2)
                |> List.minimum
                |> Maybe.withDefault (60 * k)
                |> clamp (30 * k) (60 * k)
        )
        points



-- VIEW


{-| A balloon flight in progress; `launched` switches on the CSS transition.
-}
type alias Flight =
    { from : Int, to : Int, launched : Bool }


{-| What `view` draws. `board` must come from `boardFor` / `syncBoard` for
the same layout and `game.map`, and `options` must be `Game.moveOptions game`
(the app caches both, see `Main`); keeping them the same values between
views lets the static layers be skipped.
-}
type alias Config msg =
    { board : Board
    , game : Model
    , options : List Move
    , seaCosts : Dict.Dict Int Int
    , sailTargets : List Int
    , busy : Bool
    , flight : Maybe Flight
    , compass : ( Float, Float )
    , moving : Bool
    , facingLeft : Bool
    , earlyEnd : Maybe Int
    , moneyDrop : Maybe Int
    , flipping : Maybe Int
    , walking : Maybe ( List Int, Int )
    , decorations : { monster : ( Float, Float ), sketch : ( Float, Float ) }
    , craft : Craft
    , flyMode : Bool
    , sailMode : Bool
    , themeArt : { seaDecorations : Bool, coinBack : String, coinFace : Stone -> Maybe String }
    , onTap : Int -> msg
    , admired : Maybe Int
    , onSlot : Int -> msg
    , onCraft : msg
    , onSail : msg
    , onBackdrop : msg
    , stamps : List Stamp
    , freshStamp : Maybe String
    , stampTab : Maybe String
    , dieHalf : Float
    , onStamp : String -> msg
    , onStampKey : String -> String -> Maybe msg
    }


{-| A postcard stamp in the album (see `viewStamps`): `id` is the event's
slug, `picture` its card picture in the theme (if any), `label` the Finnish
aria-label.
-}
type alias Stamp =
    { id : String, picture : Maybe String, label : String }


{-| The theme's flying craft (see `Theme`).
-}
type alias Craft =
    { art : String, flight : String, bob : Float }


{-| How the piece is drawn right now.
-}
type alias Piece =
    { hidden : Bool, moving : Bool, facingLeft : Bool, at : Int }


num : Float -> String
num =
    String.fromFloat


{-| The drawn radius of a node (its coin), grown with the map's scale.
-}
nodeRadius : Map -> Node -> Float
nodeRadius gameMap n =
    gameMap.scale
        * (if Map.isStop n.kind then
            20

           else
            12
          )


{-| How much the pieces standing on the map (the party, the ship, the forts
and towns, the craft) grow at the map's scale: less than the coins, so they
do not crowd the board.
-}
pieceScale : Map -> Float
pieceScale gameMap =
    1 + 0.4 * (gameMap.scale - 1)


{-| Children drawn `s` times larger around the local origin (left as they
are at 1).
-}
scaledBy : Float -> List (Svg msg) -> List (Svg msg)
scaledBy s children =
    if s == 1 then
        children

    else
        [ g [ A.transform ("scale(" ++ num s ++ ")") ] children ]


{-| An art image; `dir` is the theme's art folder relative to `art/`.
-}
art : String -> String -> Float -> Float -> Float -> Float -> List (Svg.Attribute msg) -> Svg msg
art dir file x y w h attrs =
    Svg.image
        ([ A.xlinkHref ("art/" ++ dir ++ file)
         , Html.Attributes.attribute "href" ("art/" ++ dir ++ file)
         , A.x (num x)
         , A.y (num y)
         , A.width (num w)
         , A.height (num h)
         ]
            ++ attrs
        )
        []


{-| The map. While a walk is pending, everything is drawn in a greyed layer
and only the positions this throw can reach (plus the piece and, while it
walks, its route) are drawn bright on top.
-}
view : Config msg -> Html msg
view config =
    let
        lay =
            config.board.layout

        game =
            config.game

        vb =
            lay.viewBox

        nodes =
            Map.nodeList game.map

        -- (`[]` and `config.options` both keep their reference between
        -- views, so the lazy layers below that take `options` stay cached)
        options =
            if config.busy then
                []

            else
                config.options

        -- the piece walking its picked path: ( path, index of the node it is on )
        ( walkedPath, pieceAt ) =
            case config.walking of
                Just ( path, index ) ->
                    ( List.take (index + 1) path, List.drop index path |> List.head |> Maybe.withDefault game.position )

                Nothing ->
                    ( [], game.position )

        -- grey board while a walk is pending or being walked
        -- the board dims while the piece walks, and while the player is
        -- choosing a balloon flight (fly mode), so only the destinations light up
        dimmed =
            config.flyMode
                || config.sailMode
                || (case game.phase of
                        Walking _ ->
                            True

                        _ ->
                            False
                   )

        -- the walk's destinations (each tap walks its whole path) and the
        -- flights the player can afford now (only offered in fly mode)
        { steps, affordable, flyTargets } =
            movesOf options config.flyMode

        sailTargets =
            if config.sailMode then
                config.sailTargets

            else
                []

        -- the craft and fly mode exist only while a flight is affordable
        flyLinks =
            affordable

        -- after a throw only the reachable positions light up (no paths);
        -- while the piece walks, the route it takes is lit
        routes =
            List.map2 Tuple.pair walkedPath (List.drop 1 walkedPath)

        tappable =
            if config.sailMode then
                sailTargets

            else
                steps ++ flyTargets

        -- in fly mode every balloon route lights up; in sail mode the 1-2 sea
        -- steps light up
        reachEdge e =
            List.member ( e.from, e.to ) routes
                || List.member ( e.to, e.from ) routes
                || (config.flyMode && e.transport == Air)
                || (config.sailMode
                        && e.transport
                        == Sea
                        && (e.from == game.position || e.to == game.position || (List.member e.from sailTargets && List.member e.to sailTargets))
                   )

        ctx =
            { lay = lay, game = game, steps = steps, flyTargets = flyTargets, flipping = config.flipping }

        bright =
            List.filter (\n -> List.member n.id steps || List.member n.id flyTargets || List.member n.id sailTargets || List.member n.id walkedPath || n.id == game.position) nodes

        ( compassX, compassY ) =
            config.compass
    in
    svg
        [ A.viewBox (String.join " " (List.map num [ vb.x, vb.y, vb.w, vb.h ]))
        , A.preserveAspectRatio "xMidYMid meet"
        , A.class "map"
        , Html.Attributes.id "map"
        ]
        [ -- the static layers are lazy: redrawn only when their arguments
          -- change (never while the die is dragged)
          -- (the defs and the ground read only the map, so they take
          -- `game.map`: a throw or a coin keeps them cached)
          Svg.Lazy.lazy2 viewDefs config.board game.map
        , g
            [ A.class
                (if dimmed then
                    "map__board map__board--dim"

                 else
                    "map__board"
                )
            ]
            [ Svg.Lazy.lazy2 viewGroundLayer config.board game.map
            , art lay.artDir "compass-rose.svg" (compassX - 70) (compassY - 70) 140 140 [ A.class "art-piece map__compass" ]
            , Svg.Lazy.lazy5 viewRoutes config.board game options config.flyMode config.flight
            , if config.themeArt.seaDecorations then
                viewDecorations lay config.decorations

              else
                text ""
            , Svg.Lazy.lazy viewPorts config.board
            , Svg.Lazy.lazy6 viewNodes config.board game options config.flyMode config.flipping dimmed
            ]
        , if dimmed then
            -- the dim veil (a plain translucent rect, no filter) and the lit
            -- layer on top: the step rings pulse only there
            g []
                [ Svg.rect [ A.x (num vb.x), A.y (num vb.y), A.width (num vb.w), A.height (num vb.h), A.class "map__veil" ] []
                , g [ A.class "map__lit" ]
                    [ routeLayers [ "route-halo route-halo--outer", "route-halo" ] (List.filterMap (viewEdge lay game (always False)) (List.filter reachEdge game.map.edges))
                    , g [] (List.map (viewNode ctx) bright)
                    ]
                ]

          else
            text ""
        , viewWalkedPath lay game walkedPath
        , viewEarlyEnd lay game config.earlyEnd
        , if config.flyMode || config.sailMode then
            -- tapping anywhere but a target leaves fly/sail mode
            Svg.rect [ A.x (num vb.x), A.y (num vb.y), A.width (num vb.w), A.height (num vb.h), A.class "flymode__backdrop", onClick config.onBackdrop ] []

          else
            text ""
        , viewHits lay game config.onTap tappable
        , viewStepFares lay game steps config.seaCosts
        , viewTrapRing lay game pieceAt
        , viewShip lay game { hidden = config.flight /= Nothing, moving = config.moving, facingLeft = config.facingLeft, at = pieceAt }
        , viewGoal lay game
        , viewFlyMode lay game config flyLinks
        , viewFlyable lay game config flyLinks
        , viewSailMode lay game config sailTargets
        , viewSailable lay game config
        , viewBalloon lay game config.craft config.flight
        , Svg.Lazy.lazy viewFrame lay
        , viewStamps lay config
        , Svg.Lazy.lazy5 viewSlots lay config.themeArt.coinFace config.onSlot game config.flipping
        , viewAdmired lay config.themeArt.coinFace game config.admired
        , Svg.Lazy.lazy3 viewMoney lay game.money config.moneyDrop
        ]


{-| The coin show, in its own layer over the whole board. `view` draws the
board; Main draws the die between the two, so the flying coin passes over
the die it came from. Same viewBox as the board, so the drawing positions match.
-}
coinLayer : Config msg -> Html msg
coinLayer config =
    let
        lay =
            config.board.layout

        vb =
            lay.viewBox
    in
    svg
        [ A.viewBox (String.join " " (List.map num [ vb.x, vb.y, vb.w, vb.h ]))
        , A.preserveAspectRatio "xMidYMid meet"
        , A.class "coin-layer"
        ]
        [ viewCoinShow lay config.themeArt config.game config.flipping ]



-- GROUND


{-| The walk destinations, the affordable flights, and the flights offered
as targets (only in fly mode) among the move options.
-}
movesOf : List Move -> Bool -> { steps : List Int, affordable : List Int, flyTargets : List Int }
movesOf options flyMode =
    let
        affordable =
            List.filterMap
                (\m ->
                    case m of
                        Fly id ->
                            Just id

                        _ ->
                            Nothing
                )
                options
    in
    { steps =
        List.filterMap
            (\m ->
                case m of
                    WalkTo id ->
                        Just id

                    _ ->
                        Nothing
            )
            options
    , affordable = affordable
    , flyTargets =
        if flyMode then
            affordable

        else
            []
    }


{-| The SVG defs: the sea tile pattern and each island's mask.
-}
viewDefs : Board -> Map -> Svg msg
viewDefs board gameMap =
    Svg.defs []
        (Svg.pattern [ A.id "seaTile", A.width "240", A.height "240", A.patternUnits "userSpaceOnUse" ]
            [ art board.layout.artDir "sea-tile.svg" 0 0 240 240 [] ]
            :: List.map (islandMask board gameMap) gameMap.landmasses
        )


viewGroundLayer : Board -> Map -> Svg msg
viewGroundLayer board gameMap =
    g [] (viewGround board gameMap)


{-| The routes; in fly mode the affordable flights from the piece are lit,
and so is the flight in progress.
-}
viewRoutes : Board -> Model -> List Move -> Bool -> Maybe Flight -> Svg msg
viewRoutes board game options flyMode flight =
    let
        flyLit =
            (movesOf options flyMode).flyTargets

        highlightEdge e =
            (e.from == game.position && List.member e.to flyLit)
                || (e.to == game.position && List.member e.from flyLit)

        flightEdge e =
            case flight of
                Just f ->
                    e.transport == Air && ((e.from == f.from && e.to == f.to) || (e.from == f.to && e.to == f.from))

                Nothing ->
                    False
    in
    routeLayers [ "route-halo" ] (List.filterMap (viewEdge board.layout game (\e -> highlightEdge e || flightEdge e)) game.map.edges)


{-| A fort or a town at each named place (not the swamp dots).
-}
viewPorts : Board -> Svg msg
viewPorts board =
    g [] (List.map (viewPort board.layout board.map) (List.filter (\n -> Map.isStop n.kind && n.kind /= Special Swamp) (Map.nodeList board.map)))


{-| Every node: its coin (or empty spot) and the rings of the reachable ones.
-}
viewNodes : Board -> Model -> List Move -> Bool -> Maybe Int -> Bool -> Svg msg
viewNodes board game options flyMode flipping dimmed =
    let
        moves =
            movesOf options flyMode

        -- the dimmed board leaves the step rings to the lit layer
        steps =
            if dimmed then
                []

            else
                moves.steps
    in
    g [] (List.map (viewNode { lay = board.layout, game = game, steps = steps, flyTargets = moves.flyTargets, flipping = flipping }) (Map.nodeList game.map))


{-| The ground of the board: the sea tile, then each island (ink coast,
sand, green, a lighter glade and its art).
-}
viewGround : Board -> Map -> List (Svg msg)
viewGround board gameMap =
    let
        lay =
            board.layout

        vb =
            lay.viewBox

        whole cls attrs =
            Svg.rect ([ A.x (num vb.x), A.y (num vb.y), A.width (num vb.w), A.height (num vb.h), A.class cls ] ++ attrs) []
    in
    [ whole "map__sea" [ A.fill "url(#seaTile)" ]
    , whole "map__deep" []
    , g [] (List.map (viewLandmass board "map__shallows-outer") gameMap.landmasses)
    , g [] (List.map (viewLandmass board "map__shallows") gameMap.landmasses)
    , g [] (List.map (viewLandmass board "map__coast") gameMap.landmasses)
    , g [] (List.map (viewLandmass board "map__land") gameMap.landmasses)
    , g [] (List.map (viewLandmass board "map__green") gameMap.landmasses)
    , g [] (List.map (viewGlade board gameMap) gameMap.landmasses)
    , g [] (List.map (viewIsland board gameMap) gameMap.landmasses)
    ]



-- DECORATIONS


{-| A sea serpent (110x62, art centre) and a galleon sketch (80x74) in free
sea spots found by `freeSpot`.
-}
viewDecorations : Layout -> { monster : ( Float, Float ), sketch : ( Float, Float ) } -> Svg msg
viewDecorations lay { monster, sketch } =
    let
        ( mx, my ) =
            monster

        ( sx, sy ) =
            sketch
    in
    g []
        [ art lay.artDir "sea-monster.svg" (mx - 55) (my - 31) 110 62 [ A.class "art-piece map__deco" ]
        , art lay.artDir "ship-sketch.svg" (sx - 40) (sy - 37) 80 74 [ A.class "art-piece map__deco" ]
        ]


-- ISLANDS


{-| Island art for a landmass, chosen from its shape: a compact island (box
at most 1.3:1 and up to 10 nodes) gets the small sandbar, a wider one the
palm or the rocky island, picked by a hash of the landmass (deterministic
per map, so per seed).
-}
islandArt : Int -> Float -> Int -> String
islandArt hash aspect size =
    if aspect <= 1.3 && size <= 10 then
        "island-small.svg"

    else if modBy 2 (abs hash) == 0 then
        "island-palm.svg"

    else
        "island-rocky.svg"


{-| Native size of each island art file (its viewBox).
-}
islandArtSize : String -> ( Float, Float )
islandArtSize file =
    case file of
        "island-palm.svg" ->
            ( 240, 170 )

        "island-rocky.svg" ->
            ( 260, 180 )

        _ ->
            ( 160, 120 )


{-| Uniform scale that makes art of size `( artW, artH )` cover a `( w, h )`
box (by its larger ratio), so the art is never stretched.
-}
artCover : ( Float, Float ) -> ( Float, Float ) -> Float
artCover ( artW, artH ) ( w, h ) =
    max (w / max 1 artW) (h / max 1 artH)


landNodes : Map -> Landmass -> List Node
landNodes gameMap lm =
    List.filterMap (\id -> Map.getNode id gameMap) lm.nodeIds


{-| A hash of the landmass's generated layout (raw coordinates, so it does not
depend on the screen orientation).
-}
landHash : Map -> Landmass -> Int
landHash gameMap lm =
    landNodes gameMap lm
        |> List.foldl (\n acc -> modBy 1000003 (acc * 31 + round (n.x * 7 + n.y * 13))) (lm.id * 7919 + 17)


{-| The landmass's padded shape as a mask, so the island art follows the
generated shoreline (a little inside the sand edge).
-}
islandMask : Board -> Map -> Landmass -> Svg msg
islandMask board gameMap lm =
    -- A clip path, not a mask: WebKit renders a mask into an offscreen
    -- buffer on every repaint. Matches the organic coastline grown by 24 units.
    let
        pts =
            Dict.get lm.id board.clipPoints
                |> Maybe.withDefault (hullPoints board.layout gameMap lm)
    in
    Svg.clipPath [ A.id ("land-" ++ String.fromInt lm.id) ]
        [ polygon [ A.points pts ] [] ]


hullPoints : Layout -> Map -> Landmass -> String
hullPoints lay gameMap lm =
    landNodes gameMap lm
        |> List.map (nodeXY lay)
        |> convexHull
        |> padHull (24 * gameMap.scale)
        |> List.map (\( x, y ) -> num x ++ "," ++ num y)
        |> String.join " "


{-| A convex hull grown outwards by `r` with round corners: the hull of a
16-gon around each corner (drawn just outside the circle, so the edges sit at
`r` from the hull).
-}
padHull : Float -> List ( Float, Float ) -> List ( Float, Float )
padHull r pts =
    let
        sides =
            16

        rr =
            r / cos (pi / sides)

        ring ( x, y ) =
            List.map (\i -> ( x + rr * cos (2 * pi * toFloat i / sides), y + rr * sin (2 * pi * toFloat i / sides) )) (List.range 0 (sides - 1))
    in
    convexHull (List.concatMap ring pts)


{-| A lighter green glade in the middle of each island: the hull shrunk
towards its centroid.
-}
viewGlade : Board -> Map -> Landmass -> Svg msg
viewGlade board gameMap lm =
    let
        lay =
            board.layout

        pts =
            List.map (nodeXY lay) (landNodes gameMap lm)

        count =
            toFloat (max 1 (List.length pts))

        ( cx, cy ) =
            ( List.sum (List.map Tuple.first pts) / count, List.sum (List.map Tuple.second pts) / count )

        coast =
            Dict.get lm.id board.coasts
                |> Maybe.withDefault (convexHull pts)

        points =
            A.points
                (coast
                    |> List.map (\( x, y ) -> num (cx + (x - cx) * 0.55) ++ "," ++ num (cy + (y - cy) * 0.55))
                    |> String.join " "
                )
    in
    -- The soft edge is three wider copies at low opacity (themes that want
    -- it show them), instead of a blur filter.
    g []
        (List.map (\cls -> polygon [ points, A.class cls ] [])
            [ "map__glade-soft map__glade-soft--3", "map__glade-soft map__glade-soft--2", "map__glade-soft map__glade-soft--1", "map__glade" ]
        )


{-| Comic island art merged into a generated landmass: scaled UNIFORMLY to
cover its bounding box around the centroid (never stretched), with a small
seeded tilt and flip, masked to the hull. Landmasses with 2+ ports also get a small sandbar detail in their
emptiest spot.
-}
viewIsland : Board -> Map -> Landmass -> Svg msg
viewIsland board gameMap lm =
    let
        lay =
            board.layout

        nodes =
            landNodes gameMap lm

        pts =
            List.map (nodeXY lay) nodes

        count =
            toFloat (max 1 (List.length pts))

        ( cx, cy ) =
            ( List.sum (List.map Tuple.first pts) / count, List.sum (List.map Tuple.second pts) / count )

        span f =
            (List.maximum (List.map f pts) |> Maybe.withDefault 0) - (List.minimum (List.map f pts) |> Maybe.withDefault 0)

        w =
            span Tuple.first + 90

        h =
            span Tuple.second + 90

        hash =
            landHash gameMap lm

        tilt =
            toFloat (modBy 13 (hash // 10) - 6)

        flip =
            if modBy 2 (hash // 100) == 0 then
                "1"

            else
                "-1"

        ports =
            List.length (List.filter (\n -> Map.isStop n.kind && n.kind /= Special Swamp) nodes)

        clearance ( x, y ) =
            pts |> List.map (\( px, py ) -> sqrt ((px - x) ^ 2 + (py - y) ^ 2)) |> List.minimum |> Maybe.withDefault 0

        detailSpot =
            (Dict.get lm.id board.hulls |> Maybe.withDefault [])
                |> List.map (\( x, y ) -> ( (x + cx) / 2, (y + cy) / 2 ))
                |> (::) ( cx, cy )
                |> List.sortBy (\p -> -(clearance p))
                |> List.head

        detail =
            case ( ports >= 2, detailSpot ) of
                ( True, Just ( dx, dy ) ) ->
                    [ art lay.artDir "island-small.svg" (dx - 40) (dy - 30) 80 60 [ A.class "art-piece map__island-detail" ] ]

                _ ->
                    []
    in
    g [ A.clipPath ("url(#land-" ++ String.fromInt lm.id ++ ")") ]
        (g
            [ A.transform ("translate(" ++ num cx ++ " " ++ num cy ++ ") rotate(" ++ num tilt ++ ") scale(" ++ flip ++ " 1)") ]
            [ let
                file =
                    islandArt hash (max w h / max 1 (min w h)) (List.length nodes)

                ( artW, artH ) =
                    islandArtSize file

                k =
                    artCover ( artW, artH ) ( w, h )
              in
              art lay.artDir file (-artW * k / 2) (-artH * k / 2) (artW * k) (artH * k) [ A.class "art-piece map__island" ]
            ]
            :: detail
        )


viewLandmass : Board -> String -> Landmass -> Svg msg
viewLandmass board cls lm =
    polygon
        [ A.points
            (Dict.get lm.id board.coastPoints
                |> Maybe.withDefault (Dict.get lm.id board.hullPoints |> Maybe.withDefault "")
            )
        , A.class cls
        ]
        []


{-| The routes, with each halo class drawn under them as a copy of the same
lines (the theme styles it wider and faint). A filter halo would be redrawn on
every repaint in older WebKit.
-}
routeLayers : List String -> List (Svg msg) -> Svg msg
routeLayers halos edges =
    g [] (List.map (\cls -> g [ A.class cls ] edges) halos ++ [ g [ A.class "routes" ] edges ])


viewEdge : Layout -> Model -> (Edge -> Bool) -> Edge -> Maybe (Svg msg)
viewEdge lay model highlighted e =
    case ( Map.getNode e.from model.map, Map.getNode e.to model.map ) of
        ( Just a, Just b ) ->
            let
                ( ax, ay ) =
                    nodeXY lay a

                ( bx, by ) =
                    nodeXY lay b

                kind =
                    case e.transport of
                        Land ->
                            "route route--land"

                        Sea ->
                            "route route--sea"

                        Air ->
                            "route route--air"
            in
            Just
                (line
                    [ A.x1 (num ax)
                    , A.y1 (num ay)
                    , A.x2 (num bx)
                    , A.y2 (num by)
                    , A.class
                        (if highlighted e then
                            kind ++ " route--lit"

                         else
                            kind
                        )
                    ]
                    []
                )

        _ ->
            Nothing


{-| A fort or a town standing just above each named place (not the swamp
dots).
-}
viewPort : Layout -> Map -> Node -> Svg msg
viewPort lay gameMap n =
    let
        ( x, y ) =
            nodeXY lay n

        file =
            if n.kind == Start || modBy 2 n.id == 0 then
                "port-fort.svg"

            else
                "port-town.svg"

        s =
            pieceScale gameMap
    in
    -- 70x60 image (grown by `pieceScale`), ground point (35, 52) a little
    -- above the coin's centre (14 of its 20 units, grown with the coin).
    art lay.artDir file (x - 35 * s) (y - 52 * s - 14 * gameMap.scale) (70 * s) (60 * s) [ A.class "art-piece map__port" ]


type alias Ctx =
    { lay : Layout
    , game : Model
    , steps : List Int
    , flyTargets : List Int
    , flipping : Maybe Int
    }


coinClass : Stone -> String
coinClass stone =
    case stone of
        Treasure ->
            "coin--treasure"

        Ruby ->
            "coin--ruby"

        Emerald ->
            "coin--emerald"

        Topaz ->
            "coin--topaz"

        Pirates ->
            "coin--pirates"

        TreasureMap ->
            -- (the treasure map keeps the old horseshoe colour class the themes style)
            "coin--horseshoe"

        Blank ->
            "coin--blank"


{-| A coin, board-game style: a plain disc in its front colour. Only the
treasure (the goal) uses the comic chest art (120x110, chest centre at
(62,80)), so it stands out.
-}
coinDisc : String -> Float -> Float -> Float -> Stone -> String -> Svg msg
coinDisc dir x y r stone extra =
    if stone == Treasure then
        let
            s =
                r * 2.6 / 110
        in
        art dir "coin-treasure.svg" (x - 62 * s) (y - 80 * s + r * 0.4) (120 * s) (110 * s) [ A.class ("art-piece " ++ extra) ]

    else
        circle [ A.cx (num x), A.cy (num y), A.r (num r), A.class ("coin " ++ coinClass stone ++ " " ++ extra) ] []


{-| A face-down coin: the same plain back on every coin.
-}
coinBack : Float -> Float -> Float -> String -> Svg msg
coinBack x y r extra =
    circle [ A.cx (num x), A.cy (num y), A.r (num r), A.class ("coin coin--back " ++ extra) ] []


{-| Timing and size of the coin-opening show, all in one place. The coin
flies from its node to the board centre growing to `dieScale` times the die
size, holds its back, flips, holds its face, then shrinks into its border
slot. Milliseconds; `revealAt` is when the face shows (the flip sound).
-}
coinShow :
    { flyMs : Int
    , holdBackMs : Int
    , flipMs : Int
    , holdFaceMs : Int
    , returnMs : Int
    , dieScale : Float
    , diePx : Float
    }
coinShow =
    { flyMs = 600
    , holdBackMs = 800
    , flipMs = 400
    , holdFaceMs = 500
    , returnMs = 600
    , dieScale = 1.5
    , diePx = 108
    }


{-| Milliseconds from the turn until the coin's face shows.
-}
coinRevealMs : Int
coinRevealMs =
    coinShow.flyMs + coinShow.holdBackMs + coinShow.flipMs // 2


{-| Milliseconds the whole coin show takes.
-}
coinShowMs : Int
coinShowMs =
    coinShow.flyMs + coinShow.holdBackMs + coinShow.flipMs + coinShow.holdFaceMs + coinShow.returnMs


{-| The coin show for the coin just turned (`flipping`), drawn on top of the
map. One `g` is moved and scaled by CSS animations whose timings come from
`coinShow` through custom properties; the back (the theme's close-up coin back)
squashes
away and the face (plain disc, or the treasure chest) unsquashes.
-}
viewCoinShow : Layout -> { a | coinBack : String, coinFace : Stone -> Maybe String } -> Model -> Maybe Int -> Svg msg
viewCoinShow lay themeArt model flipping =
    case ( flipping, flipping |> Maybe.andThen (\id -> Dict.get id model.turned) ) of
        ( Just id, Just stone ) ->
            let
                vb =
                    lay.viewBox

                r =
                    Map.getNode id model.map |> Maybe.map (nodeRadius model.map) |> Maybe.withDefault 12

                ( nx, ny ) =
                    Map.getNode id model.map |> Maybe.map (nodeXY lay) |> Maybe.withDefault ( 0, 0 )

                ( cx, cy ) =
                    ( vb.x + vb.w / 2, vb.y + vb.h / 2 )

                ( sx, sy ) =
                    slotPositions lay (List.length model.collected)
                        |> List.reverse
                        |> List.head
                        |> Maybe.withDefault ( cx, cy )

                big =
                    coinShow.dieScale * coinShow.diePx / 2 / lay.scale / r

                ms n =
                    String.fromInt n ++ "ms"

                -- custom properties need the style attribute (Elm's `style` drops them)
                vars =
                    cssVars
                        [ ( "--nx", num nx ++ "px" )
                        , ( "--ny", num ny ++ "px" )
                        , ( "--cx", num cx ++ "px" )
                        , ( "--cy", num cy ++ "px" )
                        , ( "--sx", num sx ++ "px" )
                        , ( "--sy", num sy ++ "px" )
                        , ( "--big", num big )
                        , ( "--small", num (slotRadius / r) )
                        , ( "--fly", ms coinShow.flyMs )
                        , ( "--return", ms coinShow.returnMs )
                        , ( "--return-at", ms (coinShowMs - coinShow.returnMs) )
                        , ( "--half", ms (coinShow.flipMs // 2) )
                        , ( "--flip-at", ms (coinShow.flyMs + coinShow.holdBackMs) )
                        , ( "--face-at", ms coinRevealMs )
                        ]
            in
            g
                [ A.class "coinshow", vars ]
                [ Svg.ellipse [ A.cx "0", A.cy (num (r * 0.9)), A.rx (num r), A.ry (num (r * 0.3)), A.class "coinshow__shadow" ] []
                , art "" themeArt.coinBack (-r * 200 / 184) (-r * 200 / 184) (r * 400 / 184) (r * 400 / 184) [ A.class "art-piece coinshow__back" ]
                , g [ A.class "coinshow__front" ]
                    [ case themeArt.coinFace stone of
                        -- the theme's rendered face, framed like the back
                        Just face ->
                            art "" face (-r * 200 / 184) (-r * 200 / 184) (r * 400 / 184) (r * 400 / 184) [ A.class "art-piece" ]

                        Nothing ->
                            coinDisc lay.artDir 0 0 r stone ""
                    , mapOnCoin lay model stone 0 0 r
                    ]
                ]

        _ ->
            text ""


viewNode : Ctx -> Node -> Svg msg
viewNode ctx n =
    let
        ( x, y ) =
            nodeXY ctx.lay n

        r =
            nodeRadius ctx.game.map n

        k =
            ctx.game.map.scale

        at radius cls =
            circle [ A.cx (num x), A.cy (num y), A.r (num radius), A.class cls ] []

        -- a turned coin leaves its node for the border; the spot stays empty
        empty =
            at (r * 0.55) "node node--empty"

        base =
            case Dict.get n.id ctx.game.turned of
                Just stone ->
                    empty

                Nothing ->
                    if Dict.member n.id ctx.game.stones then
                        coinBack x y r ""

                    else
                        at r "node node--empty"

        stepClass =
            case ctx.game.phase of
                Walking walk ->
                    if walk.roll == Nothing then
                        "node__step node__step--free"

                    else
                        "node__step"

                _ ->
                    "node__step"

        rings =
            List.filterMap identity
                [ if List.member n.id ctx.steps then
                    Just (at (r + 14 * k) stepClass)

                  else
                    Nothing
                , if List.member n.id ctx.flyTargets then
                    Just (at (r + 14 * k) "node__fly")

                  else
                    Nothing
                ]
    in
    g [] (rings ++ [ base ])



-- BORDER: COLLECTED COINS AND MONEY


slotRadius : Float
slotRadius =
    16


{-| The board frame over the whole viewport. On a phone it is drawn at
`phoneFrameScale`, a thin edge; the image keeps one frame unit per (scaled)
drawing unit, so every theme's frame shrinks alike.

The image is the theme's `frame.webp`, pre-rendered from its `frame.svg` by
`tools/frame/build.sh` at 2 pixels per frame unit and drawn as a CSS
border-image: the corners (`frameSlice` units square) keep their size and only
the middle of each edge stretches, so the coin band (slot centres at
`bandCentre`) and the ink rule stay where the SVG had them. The SVG's noise
filters were recomputed on every repaint; the raster is not.

-}
viewFrame : Layout -> Svg msg
viewFrame lay =
    -- The frame is a CSS box inside a foreignObject, not an SVG <image>: iOS
    -- Safari sized the old percent-based frame.svg <image> from a fallback
    -- size, which stretched the coin band over half the screen. A CSS box
    -- always gives it the right size.
    let
        vb =
            lay.viewBox

        -- frame units per corner slice (2 px per unit in frame.webp)
        frameSlice =
            128

        ( k, w, h ) =
            if lay.phone then
                ( phoneFrameScale, vb.w / phoneFrameScale, vb.h / phoneFrameScale )

            else
                ( 1, vb.w, vb.h )
    in
    g [ A.transform ("translate(" ++ num vb.x ++ " " ++ num vb.y ++ ") scale(" ++ num k ++ ")") ]
        [ Svg.foreignObject [ A.x "0", A.y "0", A.width (num w), A.height (num h), A.class "art-frame" ]
            [ Html.div
                [ Html.Attributes.class "art-frame__box"
                , Html.Attributes.style "box-sizing" "border-box"
                , Html.Attributes.style "border" (num frameSlice ++ "px solid transparent")
                , Html.Attributes.style "border-image"
                    ("url(\"art/" ++ lay.artDir ++ "frame.webp\") " ++ num (2 * frameSlice) ++ " stretch")
                ]
                []
            ]
        ]


{-| Slots on the board frame for the turned coins: along the top edge, then
down the right edge (leaving the bottom right for the money), then down the
left edge (leaving the bottom left for the die), then a second row.
-}
slotPositions : Layout -> Int -> List ( Float, Float )
slotPositions lay count =
    if lay.phone then
        List.take count (phoneSlots lay)

    else
        bandSlots lay count


{-| Where the coin slots and the purse go on a phone: in the sea strips
beyond the drawing's long ends (top and bottom on a portrait screen, left
and right on a landscape one). The slots fill the top / right strip first
and spill into the other one (the die's) only when it is full. The first slot line is about 50px in from the
screen edge, clear of a notch or a rounded corner; the purse pile sits in the
bottom-right corner, its columns wrapping into rows that fit the strip; the
bottom-left corner (a square as wide as the strip, `dock`) is the resting
die's.
-}
phoneGeometry :
    Layout
    ->
        { strip : Float
        , inset : Float
        , lines : Int
        , corner : Float
        , muteEnd : Float
        , pileX : Float
        , pileY : Float
        , pileCols : Int
        , pileRows : Int
        , pileLeft : Float
        , pileTop : Float
        , dock : Float
        }
phoneGeometry lay =
    let
        s =
            lay.scale

        vb =
            lay.viewBox

        strip =
            if lay.rotated then
                -lay.viewBox.y

            else
                -lay.viewBox.x

        inset =
            min (50 / s) (strip / 2)

        pileX =
            vb.x + vb.w - inset

        pileY =
            if lay.rotated then
                vb.y + vb.h - inset

            else
                vb.y + vb.h - 34 / s

        pileCols =
            if lay.rotated then
                clamp 1 10 (floor (vb.w * 0.55 / pileColumnGap))

            else
                clamp 1 10 (floor ((strip - inset - 16) / pileColumnGap) + 1)

        pileRows =
            (10 + pileCols - 1) // pileCols
    in
    { strip = strip
    , inset = inset
    , lines = max 1 (floor ((strip - inset - slotRadius - 4) / slotGap) + 1)
    , corner = 30 / s
    , muteEnd = 60 / s + slotRadius
    , pileX = pileX
    , pileY = pileY
    , pileCols = pileCols
    , pileRows = pileRows
    , pileLeft = pileX - toFloat (pileCols - 1) * pileColumnGap - 16
    , pileTop = pileY - toFloat (pileRows - 1) * pileRowGap - 63 - 6 - 30
    , dock = strip
    }


pileColumnGap : Float
pileColumnGap =
    38


pileRowGap : Float
pileRowGap =
    80


slotGap : Float
slotGap =
    slotRadius * 2 + 6


phoneSlots : Layout -> List ( Float, Float )
phoneSlots lay =
    let
        geo =
            phoneGeometry lay

        vb =
            lay.viewBox

        along from to =
            List.range 0 (max -1 (floor ((to - from) / slotGap)))
                |> List.map (\i -> from + toFloat i * slotGap)

        -- stop short of the purse where a line runs into it
        clearOfPile across =
            across + slotRadius < geo.pileTop

        at i =
            geo.inset + toFloat i * slotGap

        -- the slot strip (top / right), line by line from the screen edge
        primary i =
            if lay.rotated then
                along (vb.x + geo.muteEnd) (vb.x + vb.w - geo.corner)
                    |> List.map (\x -> ( x, vb.y + at i ))

            else
                let
                    x =
                        vb.x + vb.w - at i

                    end =
                        if x + slotRadius < geo.pileLeft then
                            vb.y + vb.h - geo.corner

                        else
                            geo.pileTop - slotRadius - 6
                in
                along (vb.y + geo.corner) end |> List.map (\y -> ( x, y ))

        -- only if that is full: the die's strip, between the mute button or
        -- the die's dock and the purse
        overflow i =
            if lay.rotated then
                let
                    y =
                        vb.y + vb.h - at i

                    end =
                        if clearOfPile y then
                            vb.x + vb.w - geo.corner

                        else
                            geo.pileLeft - slotRadius - 6
                in
                along (vb.x + geo.dock + slotRadius + 6) end |> List.map (\x -> ( x, y ))

            else
                along (vb.y + geo.muteEnd) (vb.y + vb.h - geo.dock - slotRadius - 6)
                    |> List.map (\y -> ( vb.x + at i, y ))

        lines =
            List.range 0 (geo.lines - 1)
    in
    List.concatMap primary lines ++ List.concatMap overflow lines


{-| The slots in the wide frame band (tablets and desktops).
-}
bandSlots : Layout -> Int -> List ( Float, Float )
bandSlots lay count =
    let
        vb =
            lay.viewBox

        gap =
            slotRadius * 2 + 6

        topY =
            vb.y + bandCentre

        rightX =
            vb.x + vb.w - bandCentre

        leftX =
            vb.x + bandCentre

        along from to =
            List.range 0 (max -1 (floor ((to - from) / gap)))
                |> List.map (\i -> from + toFloat i * gap)

        top =
            along (vb.x + 70 + 48 / lay.scale) (vb.x + vb.w - 70) |> List.map (\x -> ( x, topY ))

        right =
            along (topY + 60) (vb.y + vb.h - 150) |> List.map (\y -> ( rightX, y ))

        left =
            along (topY + 60) (vb.y + vb.h - 140 / lay.scale - 20) |> List.map (\y -> ( leftX, y ))

        second =
            List.map (\( x, y ) -> ( x, y + gap )) top

        all =
            top ++ right ++ left ++ second
    in
    List.take count all


{-| The turned coins on the board frame, in turn order, drawn with the
theme's rendered faces when it has them (flat discs otherwise). The one being turned
right now (`flipping`) is still in its coin show (`viewCoinShow`).
-}
viewSlots : Layout -> (Stone -> Maybe String) -> (Int -> msg) -> Model -> Maybe Int -> Svg msg
viewSlots lay coinFace onSlot model flipping =
    let
        order =
            List.reverse model.collected

        newest =
            List.head model.collected
    in
    g [ A.class "slots" ]
        (List.map2
            (\id ( sx, sy ) ->
                case Dict.get id model.turned of
                    Just stone ->
                        -- the coin being shown is still on its way to the slot
                        if newest == Just id && flipping == Just id then
                            text ""

                        else
                            g [ A.class "slot", onClick (onSlot id), Html.Attributes.attribute "data-slot" (String.fromInt id) ]
                                [ case coinFace stone of
                                    -- the theme's rendered face, framed like the centre reveal
                                    -- (the small copy, over a hard shadow disc: the face's
                                    -- coin radius is exactly `slotRadius`; cheaper than a
                                    -- CSS drop-shadow filter on every slot)
                                    Just face ->
                                        g []
                                            [ circle [ A.cx (num (sx + 1)), A.cy (num (sy + 1.5)), A.r (num slotRadius), A.fill "#1a1423", A.fillOpacity "0.5" ] []
                                            , art "" (slotFace face) (sx - slotRadius * 200 / 184) (sy - slotRadius * 200 / 184) (slotRadius * 400 / 184) (slotRadius * 400 / 184) [ A.class "art-piece slot__face" ]
                                            ]

                                    Nothing ->
                                        coinDisc lay.artDir sx sy slotRadius stone ""
                                , mapOnCoin lay model stone sx sy slotRadius
                                , circle [ A.cx (num sx), A.cy (num sy), A.r (num (slotRadius + 4)), A.class "slot__hit" ] []
                                ]

                    Nothing ->
                        text ""
            )
            order
            (slotPositions lay (List.length order))
        )


{-| The small copy of a rendered coin face for the frame slots:
`coins/faces/<name>.webp` (800 px) becomes `coins/faces/<name>-256.webp`. A
slot coin is drawn about 35 CSS px wide, so the big render would only cost
memory (about 2.5 MB decoded each); the coin show and the admired coin keep
the big one. Other faces (the SVG treasure-map coin) stay as they are.
-}
slotFace : String -> String
slotFace face =
    if String.contains "coins/faces/" face && String.endsWith ".webp" face then
        String.dropRight 5 face ++ "-256.webp"

    else
        face


{-| On a treasure-map coin (centre `cx`, `cy`, coin radius `r`): a mini copy
of this game's map, its islands, with an X where the
treasure lies. Nothing for other coins.
-}
mapOnCoin : Layout -> Model -> Stone -> Float -> Float -> Float -> Svg msg
mapOnCoin lay model stone cx cy r =
    if stone /= TreasureMap then
        text ""

    else
        let
            -- the board fits inside the coin's inner field (radius ~0.76r)
            k =
                0.74 * r / sqrt ((Tuple.first (boardSize lay) / 2) ^ 2 + (Tuple.second (boardSize lay) / 2) ^ 2)

            -- in the board's own orientation (turned on portrait screens)
            ( bw, bh ) =
                boardSize lay

            pt p =
                let
                    ( x, y ) =
                        project lay p
                in
                ( cx + (x - bw / 2) * k, cy + (y - bh / 2) * k )

            pts list =
                String.join " " (List.map (\( x, y ) -> num x ++ "," ++ num y) list)

            hullOf ids =
                ids |> List.filterMap (\id -> Map.getNode id model.map) |> List.map (\n -> pt ( n.x, n.y )) |> convexHull

            pad =
                A.strokeWidth (num (70 * k))

            ground =
                List.map (\lm -> polygon [ A.points (pts (hullOf lm.nodeIds)), A.class "minimap__land", pad ] []) model.map.landmasses

            treasure =
                (Dict.toList model.stones ++ Dict.toList model.turned)
                    |> List.filter (\( _, s ) -> s == Treasure)
                    |> List.head
                    |> Maybe.andThen (\( id, _ ) -> Map.getNode id model.map)

            cross =
                case treasure of
                    Just n ->
                        let
                            ( tx, ty ) =
                                pt ( n.x, n.y )

                            d =
                                r * 0.1

                            stroke =
                                A.strokeWidth (num (r * 0.055))
                        in
                        [ line [ A.x1 (num (tx - d)), A.y1 (num (ty - d)), A.x2 (num (tx + d)), A.y2 (num (ty + d)), A.class "minimap__x", stroke ] []
                        , line [ A.x1 (num (tx - d)), A.y1 (num (ty + d)), A.x2 (num (tx + d)), A.y2 (num (ty - d)), A.class "minimap__x", stroke ] []
                        ]

                    Nothing ->
                        []
        in
        g [ A.class "minimap" ] (ground ++ cross)


{-| Admiring a collected coin: tap it in its slot and it grows to `scale`
times its size (capped so it always fits on the screen), moves just inside the frame, holds for `holdMs`, then shrinks
back (the grow and the shrink take `easeMs` each).
-}
admire : { scale : Float, holdMs : Int, easeMs : Int }
admire =
    { scale = 8, holdMs = 2500, easeMs = 300 }


{-| Total time a coin is shown enlarged, in milliseconds.
-}
admireMs : Int
admireMs =
    admire.holdMs + 2 * admire.easeMs


{-| The collected coin being admired, drawn on top of the board.
-}
viewAdmired : Layout -> (Stone -> Maybe String) -> Model -> Maybe Int -> Svg msg
viewAdmired lay coinFace model admired =
    let
        order =
            List.reverse model.collected

        slot id =
            List.map2 Tuple.pair order (slotPositions lay (List.length order))
                |> List.filter (\( i, _ ) -> i == id)
                |> List.head
                |> Maybe.map Tuple.second
    in
    case admired |> Maybe.andThen (\id -> Maybe.map2 Tuple.pair (slot id) (Dict.get id model.turned)) of
        Just ( ( sx, sy ), stone ) ->
            let
                vb =
                    lay.viewBox

                -- as big as `admire.scale`, but never larger than fits on screen
                k =
                    min admire.scale ((min vb.w vb.h / 2 - 24) / slotRadius)

                big =
                    slotRadius * k

                -- just in front of the border, fully inside the board
                ( tx, ty ) =
                    ( clamp (vb.x + big + 24) (vb.x + vb.w - big - 24) sx, clamp (vb.y + big + 24) (vb.y + vb.h - big - 24) sy )

                share n =
                    String.fromFloat (100 * toFloat n / toFloat admireMs) ++ "%"
            in
            g
                [ A.class "admired"
                , cssVars
                    [ ( "--sx", num sx ++ "px" )
                    , ( "--sy", num sy ++ "px" )
                    , ( "--tx", num tx ++ "px" )
                    , ( "--ty", num ty ++ "px" )
                    , ( "--k", num k )
                    , ( "--total", String.fromInt admireMs ++ "ms" )
                    , ( "--in", share admire.easeMs )
                    , ( "--out", share (admire.easeMs + admire.holdMs) )
                    ]
                ]
                [ case coinFace stone of
                    Just face ->
                        art "" face (-slotRadius * 200 / 184) (-slotRadius * 200 / 184) (slotRadius * 400 / 184) (slotRadius * 400 / 184) [ A.class "art-piece admired__face" ]

                    Nothing ->
                        coinDisc lay.artDir 0 0 slotRadius stone "admired__face"
                , mapOnCoin lay model stone 0 0 slotRadius
                ]

        Nothing ->
            text ""


-- BORDER: POSTCARD STAMPS


{-| A stamp's size in drawing units (a small landscape rectangle, the card's
3:2 picture inset in it).
-}
stampSize : { w : Float, h : Float }
stampSize =
    { w = 30, h = 22 }


{-| A stamp's footprint (width, height) on the board: the stamp tilted by
`stampTilt` plus its hard shadow, rounded up.
-}
stampFootprint : ( Float, Float )
stampFootprint =
    let
        t =
            degrees stampTilt
    in
    ( toFloat (ceiling (stampSize.w * cos t + stampSize.h * sin t + 2))
    , toFloat (ceiling (stampSize.w * sin t + stampSize.h * cos t + 2))
    )


{-| The stamps lean by this many degrees, alternately left and right, so they
read as stamps and not coins.
-}
stampTilt : Float
stampTilt =
    4


{-| The least distance between two stamp centres when a long album is fanned
out into an overlapping row.
-}
stampMinStep : Float
stampMinStep =
    10


{-| The places on the border the stamps must keep clear of (drawing units):
the resting die's `dock` (on a phone the bottom-left corner of the slot
strip; on a larger screen the corner of the frame band under the left coin
column, which the coins leave to the die), the `die` drawn at rest there
(`dieHalf` is half the die's size in CSS pixels; on a larger screen the die
rests on the board, so this is the dock again), the `mute` button's corner
(top left) and the `purse` at its largest.
-}
borderZones : Layout -> Float -> { dock : Rect, die : Rect, mute : Rect, purse : Rect }
borderZones lay dieHalf =
    let
        vb =
            lay.viewBox

        s =
            lay.scale

        muteEnd =
            60 / s + slotRadius

        mute =
            { x = vb.x, y = vb.y, w = muteEnd, h = muteEnd }
    in
    if lay.phone then
        let
            geo =
                phoneGeometry lay

            -- the die's rest spot in its dock (as `freeSpot` puts it), drawn
            -- `dieHalf` around it plus the tilted cube's extra 11px
            ( dx, dy ) =
                ( vb.x + geo.dock / 2 + 14 / s, vb.y + vb.h - geo.dock / 2 - 14 / s )

            half =
                (dieHalf + 11) / s
        in
        { dock = { x = vb.x, y = vb.y + vb.h - geo.dock, w = geo.dock, h = geo.dock }
        , die = { x = dx - half, y = dy - half, w = 2 * half, h = 2 * half }
        , mute = mute
        , purse = { x = geo.pileLeft, y = geo.pileTop, w = vb.x + vb.w - geo.pileLeft, h = vb.y + vb.h - geo.pileTop }
        }

    else
        let
            dock =
                { x = vb.x, y = vb.y + vb.h - 140 / s - 20, w = frameMargin, h = 140 / s + 20 }

            -- ten coin columns and the bills (see `viewMoney`)
            purseW =
                500
        in
        { dock = dock
        , die = dock
        , mute = mute
        , purse = { x = vb.x + vb.w - purseW, y = vb.y + vb.h - bandCentre - 63 - 8, w = purseW, h = bandCentre + 63 + 8 }
        }


{-| Where the album's `count` stamps sit (centres, in album order), on the
border opposite the coins:

  - Phone, portrait: in the bottom strip (the die's), on a line between the
    coin overflow line and the drawing, from the die to the purse.
  - Phone, landscape: in the left strip (the die's), on a line between the
    coin line and the drawing, from below the mute corner down to the die.
  - Larger screens: in the frame's bottom band (no coins there), from the
    corner to the purse.

The row keeps clear of the resting die where it can (on a short strip it may
reach under the die, never into its dock), of the mute corner and of the
purse. When the stamps do not fit side by side, the row fans out into an
overlapping one, never closer than `stampMinStep` between centres; the room
is always enough for all 19 events on a phone-sized or larger screen.

-}
stampSlots : Layout -> Float -> Int -> List ( Float, Float )
stampSlots lay dieHalf count =
    let
        vb =
            lay.viewBox

        zones =
            borderZones lay dieHalf

        ( fw, fh ) =
            stampFootprint

        -- the most stamps there can be (one per event)
        most =
            19

        need ext =
            ext + toFloat (most - 1) * stampMinStep

        -- centres along [lo, hi] (footprint edges) for an extent `ext`
        row lo hi ext =
            let
                step =
                    if count <= 1 then
                        0

                    else
                        min (ext + 4) ((hi - lo - ext) / toFloat (count - 1))
            in
            List.range 0 (count - 1) |> List.map (\i -> lo + ext / 2 + toFloat i * step)

        gap =
            4
    in
    if count <= 0 then
        []

    else if lay.phone then
        let
            geo =
                phoneGeometry lay

            -- the stamp line, just inside the coin line (drawing side)
            across ext =
                geo.inset + slotRadius + 2 + ext / 2
        in
        if lay.rotated then
            let
                hi =
                    zones.purse.x - gap

                lo =
                    min (zones.die.x + zones.die.w + gap) (hi - need fw)
                        |> max (zones.dock.x + zones.dock.w + gap)
            in
            row lo hi fw |> List.map (\x -> ( x, vb.y + vb.h - across fh ))

        else
            let
                lo =
                    zones.mute.y + zones.mute.h + gap

                hi =
                    max (zones.die.y - gap) (lo + need fh)
                        |> min (zones.dock.y - gap)
            in
            row lo hi fh |> List.map (\y -> ( vb.x + across fw, y ))

    else
        let
            hi =
                zones.purse.x - gap

            -- from the frame corner, level with the top row of coins (on a
            -- narrow screen nearer the corner, never under the left coins)
            lo =
                min (vb.x + 70 + 48 / lay.scale - slotRadius) (hi - need fw)
                    |> max (zones.dock.x + zones.dock.w + gap)
        in
        row lo hi fw |> List.map (\x -> ( x, vb.y + vb.h - bandCentre ))


{-| The perforated outline of a `w` x `h` stamp with its top-left corner at
the origin: the edges are bitten by semicircles of radius `r` every `pitch`
units, evenly spaced (an SVG path, clockwise).
-}
stampPerforation : Float -> Float -> Float -> Float -> String
stampPerforation w h r pitch =
    let
        centres len =
            let
                n =
                    max 1 (floor (len / pitch))

                margin =
                    (len - toFloat n * pitch) / 2
            in
            List.range 0 (n - 1) |> List.map (\i -> margin + pitch * (toFloat i + 0.5))

        -- a bite into the stamp: an arc to the far side of the bite (sweep 0
        -- turns inward when the outline runs clockwise)
        arcTo ( x, y ) =
            "A" ++ num r ++ " " ++ num r ++ " 0 0 0 " ++ num x ++ " " ++ num y

        lineTo ( x, y ) =
            "L" ++ num x ++ " " ++ num y
    in
    String.join " "
        (List.concat
            [ [ "M0 0" ]
            , List.concatMap (\c -> [ lineTo ( c - r, 0 ), arcTo ( c + r, 0 ) ]) (centres w)
            , [ lineTo ( w, 0 ) ]
            , List.concatMap (\c -> [ lineTo ( w, c - r ), arcTo ( w, c + r ) ]) (centres h)
            , [ lineTo ( w, h ) ]
            , List.concatMap (\c -> [ lineTo ( w - c + r, h ), arcTo ( w - c - r, h ) ]) (centres w)
            , [ lineTo ( 0, h ) ]
            , List.concatMap (\c -> [ lineTo ( 0, h - c + r ), arcTo ( 0, h - c - r ) ]) (centres h)
            , [ "Z" ]
            ]
        )

{-| The album's stamps on the border (`stampSlots`), in the order they were
earned, later ones over earlier ones. Each is a cream perforated stamp with
the event's picture inset, a hard shadow and a slight alternating tilt; no
text (the event is the aria-label). Each is a button: a tap, Enter or Space
opens it (`onStamp`), other keys go to `onStampKey` (the arrows move the
focus); only one stamp (`stampTab`, else the newest) is in the tab order.
The `freshStamp` flies in from the closing card (the middle of the screen,
card-sized) to its place.
-}
viewStamps : Layout -> Config msg -> Svg msg
viewStamps lay config =
    let
        count =
            List.length config.stamps

        vb =
            lay.viewBox

        tab =
            case config.stampTab of
                Just id ->
                    if List.any (\st -> st.id == id) config.stamps then
                        Just id

                    else
                        List.reverse config.stamps |> List.head |> Maybe.map .id

                Nothing ->
                    List.reverse config.stamps |> List.head |> Maybe.map .id

        ( w, h ) =
            ( stampSize.w, stampSize.h )

        outline =
            stampPerforation w h 1.3 4

        -- the card's width on screen (see `.postcard__card`), for the flight
        cardPx =
            min (lay.width - 32) (min 768 ((lay.height - 32) * 1.5))

        flight =
            [ ( "--fx", num (vb.x + vb.w / 2) ++ "px" )
            , ( "--fy", num (vb.y + vb.h / 2) ++ "px" )
            , ( "--fk", num (max 1 (cardPx / lay.scale / (w - 6))) )
            ]

        stamp i st ( sx, sy ) =
            let
                tilt =
                    if modBy 2 i == 0 then
                        stampTilt

                    else
                        -stampTilt

                fresh =
                    config.freshStamp == Just st.id
            in
            g
                ([ A.class
                    (if fresh then
                        "stamp stamp--fresh"

                     else
                        "stamp"
                    )
                 , Html.Attributes.id ("stamp-" ++ st.id)
                 , Html.Attributes.attribute "role" "button"
                 , Html.Attributes.attribute "tabindex"
                    (if tab == Just st.id then
                        "0"

                     else
                        "-1"
                    )
                 , Html.Attributes.attribute "aria-label" st.label
                 , Html.Attributes.attribute "data-stamp" st.id
                 , cssVars
                    ([ ( "--sx", num sx ++ "px" ), ( "--sy", num sy ++ "px" ), ( "--tilt", num tilt ++ "deg" ) ]
                        ++ (if fresh then
                                flight

                            else
                                []
                           )
                    )
                 , onClick (config.onStamp st.id)
                 , preventDefaultOn "keydown"
                    (D.field "key" D.string
                        |> D.andThen
                            (\k ->
                                if k == "Enter" || k == " " then
                                    D.succeed ( config.onStamp st.id, True )

                                else
                                    case config.onStampKey st.id k of
                                        Just m ->
                                            D.succeed ( m, True )

                                        Nothing ->
                                            D.fail "other key"
                            )
                    )
                 ]
                )
                [ Svg.rect [ A.x (num (-w / 2 - 3)), A.y (num (-h / 2 - 3)), A.width (num (w + 6)), A.height (num (h + 6)), A.class "stamp__hit" ] []
                , Svg.path [ A.d outline, A.transform ("translate(" ++ num (-w / 2 + 1.2) ++ " " ++ num (-h / 2 + 1.6) ++ ")"), A.class "stamp__shadow" ] []
                , Svg.path [ A.d outline, A.transform ("translate(" ++ num (-w / 2) ++ " " ++ num (-h / 2) ++ ")"), A.class "stamp__paper" ] []
                , case st.picture of
                    Just picture ->
                        Svg.image
                            [ A.xlinkHref picture
                            , Html.Attributes.attribute "href" picture
                            , A.x (num (-w / 2 + 3))
                            , A.y (num (-h / 2 + 3))
                            , A.width (num (w - 6))
                            , A.height (num (h - 6))
                            , A.preserveAspectRatio "xMidYMid slice"
                            , A.class "stamp__picture"
                            ]
                            []

                    Nothing ->
                        Svg.rect [ A.x (num (-w / 2 + 3)), A.y (num (-h / 2 + 3)), A.width (num (w - 6)), A.height (num (h - 6)), A.class "stamp__blank" ] []
                , Svg.rect [ A.x (num (-w / 2 - 2)), A.y (num (-h / 2 - 2)), A.width (num (w + 4)), A.height (num (h + 4)), A.rx "2", A.class "stamp__ring" ] []
                ]
    in
    if count == 0 then
        text ""

    else
        g [ A.class "stamps" ]
            (List.map3 stamp (List.range 0 (count - 1)) config.stamps (stampSlots lay config.dieHalf count))


{-| The purse as a pile on the bottom-right of the frame: one gold coin per
100 €, ten to a column (1000 €), up to ten columns; above that a green bill
per further 1000 €. New coins pop in; when money is lost (`dropFrom` is the
amount before) the lost coins fly off and fade.
-}
viewMoney : Layout -> Int -> Maybe Int -> Svg msg
viewMoney lay money dropFrom =
    let
        vb =
            lay.viewBox

        geo =
            phoneGeometry lay

        baseX =
            if lay.phone then
                geo.pileX

            else
                vb.x + vb.w - 80

        baseY =
            if lay.phone then
                geo.pileY

            else
                vb.y + vb.h - bandCentre

        coinAt i =
            let
                column =
                    i // 10

                level =
                    modBy 10 i
            in
            if lay.phone then
                ( baseX - toFloat (modBy geo.pileCols column) * pileColumnGap
                , baseY - toFloat level * 7 - toFloat (column // geo.pileCols) * pileRowGap
                )

            else
                ( baseX - toFloat column * pileColumnGap, baseY - toFloat level * 7 )

        coins amount =
            min 100 (amount // 100)

        bills amount =
            max 0 ((amount - 10000) // 1000)

        drawCoin cls i =
            let
                ( x, y ) =
                    coinAt i
            in
            Svg.ellipse [ A.cx (num x), A.cy (num y), A.rx "16", A.ry "6", A.class cls ] []

        drawBill cls i =
            Svg.rect
                [ A.x
                    (num
                        (if lay.phone then
                            baseX - 22

                         else
                            baseX - 420
                        )
                    )
                , A.y
                    (num
                        (if lay.phone then
                            geo.pileTop + 12 - toFloat i * 6

                         else
                            baseY - 8 - toFloat i * 6
                        )
                    )
                , A.width "44"
                , A.height "18"
                , A.rx "2"
                , A.class cls
                ]
                []

        lost =
            case dropFrom of
                Just before ->
                    if before > money then
                        List.map (drawCoin "money__coin money__coin--leaving") (List.range (coins money) (coins before - 1))

                    else
                        []

                Nothing ->
                    []
    in
    g [ A.class "money", Html.Attributes.attribute "aria-hidden" "true" ]
        [ g [] (List.map (drawCoin "money__coin") (List.range 0 (coins money - 1)))
        , g [] (List.map (drawBill "money__bill") (List.range 0 (bills money - 1)))
        , g [] lost
        ]


{-| The walk so far: one plain line from where the walk began to the piece.
-}
viewWalkedPath : Layout -> Model -> List Int -> Svg msg
viewWalkedPath lay model path =
    if List.length path < 2 then
        text ""

    else
        Svg.polyline
            [ A.points
                (path
                    |> List.filterMap (\id -> Map.getNode id model.map |> Maybe.map (nodeXY lay))
                    |> List.map (\( x, y ) -> num x ++ "," ++ num y)
                    |> String.join " "
                )
            , A.class "walk-path"
            ]
            []


{-| Visual cue that a walk ended before all its steps were used (a named
place, a swamp dot or a blocked route): a red ring bursting at the piece.
-}
viewEarlyEnd : Layout -> Model -> Maybe Int -> Svg msg
viewEarlyEnd lay model early =
    case early |> Maybe.andThen (\id -> Map.getNode id model.map) of
        Just n ->
            let
                ( x, y ) =
                    nodeXY lay n
            in
            circle [ A.cx (num x), A.cy (num y), A.r (num (nodeRadius model.map n + 16 * model.map.scale)), A.class "node__early" ] []

        Nothing ->
            text ""


viewHits : Layout -> Model -> (Int -> msg) -> List Int -> Svg msg
viewHits lay model onTap ids =
    let
        points =
            List.filterMap (\id -> Map.getNode id model.map |> Maybe.map (\n -> ( id, nodeXY lay n ))) ids

        radii =
            hitRadiiAt model.map.scale (List.map Tuple.second points)
    in
    g []
        (List.map2
            (\( id, ( x, y ) ) r ->
                circle
                    [ A.cx (num x)
                    , A.cy (num y)
                    , A.r (num r)
                    , A.class "node__hit"
                    , Html.Attributes.attribute "data-node" (String.fromInt id)
                    , onClick (onTap id)
                    ]
                    []
            )
            points
            radii
        )


{-| CSS custom properties as a `style` attribute (Elm's `style` setter cannot
set custom properties).
-}
cssVars : List ( String, String ) -> Svg.Attribute msg
cssVars pairs =
    Html.Attributes.attribute "style" (String.join "; " (List.map (\( k, v ) -> k ++ ": " ++ v) pairs))


translate : ( Float, Float ) -> Svg.Attribute msg
translate ( x, y ) =
    Html.Attributes.style "transform" ("translate(" ++ num x ++ "px, " ++ num y ++ "px)")


{-| The piece. On a sea dot or the islet it is the comic sloop (96x96,
waterline centre at (48, 74)); on land it is the isometric land party from
the `party-walk.svg` sprite sheet (6 frames of 120x120 side by side, ground
point (60, 100)), cycling its walk frames while `moving`, breathing when
still. It faces the direction of travel (`facingLeft` mirrors it). The
treasure chest rides along once found.
-}
viewShip : Layout -> Model -> Piece -> Svg msg
viewShip lay model piece =
    let
        pos =
            Map.getNode piece.at model.map |> Maybe.map (nodeXY lay) |> Maybe.withDefault ( 0, 0 )

        atSea =
            case Map.getNode piece.at model.map |> Maybe.map .kind of
                Just SeaPath ->
                    True

                Just Island ->
                    True

                _ ->
                    False

        facing =
            if piece.facingLeft then
                A.transform "scale(-1 1)"

            else
                A.transform "scale(1 1)"

        figure =
            if atSea then
                g [ facing ] [ art lay.artDir "ship.svg" -48 -74 96 96 [ A.class "art-piece art-ship" ] ]

            else
                g [ facing ]
                    [ Svg.svg
                        [ A.x "-48"
                        , A.y "-80"
                        , A.width "96"
                        , A.height "96"
                        , A.viewBox "0 0 120 120"
                        , A.overflow "hidden"
                        , A.class "art-piece"
                        ]
                        [ art lay.artDir
                            "party-walk.svg"
                            0
                            0
                            720
                            120
                            [ A.class
                                (if piece.moving then
                                    "party party--walking"

                                 else
                                    "party party--idle"
                                )
                            ]
                        ]
                    ]
    in
    g
        [ A.class
            ("ship"
                ++ (if piece.hidden then
                        " ship--hidden"

                    else
                        ""
                   )
                ++ (if piece.moving then
                        " ship--moving"

                    else
                        ""
                   )
            )
        , translate pos
        ]
        (scaledBy (pieceScale model.map)
            ([ circle [ A.r "30", A.class "ship__halo" ] [], circle [ A.r "30", A.class "ship__ring" ] [], figure ]
                ++ (if model.hasTreasure then
                        [ coinDisc lay.artDir 34 -48 16 Treasure "" ]

                    else
                        []
                   )
            )
        )


{-| When the player can afford a flight from this port, the theme's craft
waits here, bobbing gently (otherwise it is hidden and the player just
walks). Tapping it enters fly mode.
-}
viewFlyable : Layout -> Model -> Config msg -> List Int -> Svg msg
viewFlyable lay model config links =
    case ( links, Map.getNode model.position model.map ) of
        ( _ :: _, Just n ) ->
            let
                ( x, y ) =
                    nodeXY lay n

                s =
                    pieceScale model.map
            in
            g
                [ translate ( x + 34 * s, y - 18 * s )
                , A.class
                    (if config.flyMode then
                        "craft-wait craft-wait--active"

                     else
                        "craft-wait"
                    )
                ]
                (scaledBy s
                    [ g [ A.class "craft-bob", cssVars [ ( "--bob", num config.craft.bob ++ "px" ) ] ]
                        [ art "" config.craft.art -24 -60 48 67 [ A.class "art-piece" ] ]
                    , circle
                        [ A.cx "0"
                        , A.cy "-28"
                        , A.r "42"
                        , A.class "craft__hit"
                        , Html.Attributes.attribute "aria-label" "Ilmapallo"
                        , onClick config.onCraft
                        ]
                        []
                    ]
                )

        _ ->
            text ""


{-| When the player has < 100 € at a port with sea routes, a small free-sail
boat waits beside the port (bobbing gently with a pale-cyan dashed ring).
Tapping it enters sail mode to pick any 1–2 step sea destination for free.
-}
viewSailable : Layout -> Model -> Config msg -> Svg msg
viewSailable lay model config =
    if config.busy || config.flyMode || model.phase /= Planning || List.isEmpty config.sailTargets then
        text ""

    else
        case Map.getNode model.position model.map of
            Just n ->
                let
                    ( x, y ) =
                        nodeXY lay n

                    s =
                        pieceScale model.map
                in
                g
                    [ translate ( x - 34 * s, y - 14 * s )
                    , A.class
                        (if config.sailMode then
                            "sail-wait sail-wait--active"

                         else
                            "sail-wait"
                        )
                    ]
                    (scaledBy s
                        [ g [ A.class "craft-bob", cssVars [ ( "--bob", num config.craft.bob ++ "px" ) ] ]
                            [ circle [ A.cx "0", A.cy "-16", A.r "22", A.class "sail-wait__ring" ] []
                            , art lay.artDir "ship.svg" -22 -42 44 44 [ A.class "art-piece" ]
                            , circle [ A.cx "-6", A.cy "9", A.r "2.4", A.class "sail-wait__dot" ] []
                            , circle [ A.cx "6", A.cy "9", A.r "2.4", A.class "sail-wait__dot" ] []
                            ]
                        , circle
                            [ A.cx "0"
                            , A.cy "-18"
                            , A.r "36"
                            , A.class "sail__hit"
                            , Html.Attributes.attribute "aria-label" "Ilmainen merimatka"
                            , onClick config.onSail
                            ]
                            []
                        ]
                    )

            Nothing ->
                text ""


{-| Sail mode: each 1–2 sea-step destination glows with a pale-cyan free-sail ring.
-}
viewSailMode : Layout -> Model -> Config msg -> List Int -> Svg msg
viewSailMode lay model config targets =
    if not config.sailMode || List.isEmpty targets then
        text ""

    else
        g [ A.class "sailmode" ]
            (List.filterMap
                (\id ->
                    Map.getNode id model.map
                        |> Maybe.map
                            (\n ->
                                let
                                    ( x, y ) =
                                        nodeXY lay n

                                    k =
                                        model.map.scale
                                in
                                circle
                                    [ A.cx (num x)
                                    , A.cy (num y)
                                    , A.r (num (nodeRadius model.map n + 14 * k))
                                    , A.class "node__step node__step--free"
                                    ]
                                    []
                            )
                )
                targets
            )


{-| Fly mode: every port the craft can fly to is marked as a tappable target
with its fare as a little pile of gold coins (one per 100 €).
-}
coinPile : Float -> Float -> Float -> Int -> List (Svg msg)
coinPile x y k count =
    let
        cx =
            x + (14 + 16 * k)

        cy i =
            y + 11 - toFloat i * 5

        coins =
            List.range 0 (count - 1)
                |> List.map
                    (\i ->
                        Svg.ellipse
                            [ A.cx (num cx)
                            , A.cy (num (cy i))
                            , A.rx "12"
                            , A.ry "4.5"
                            , A.class "money__coin flymode__coin"
                            ]
                            []
                    )

        minus =
            if count > 0 then
                let
                    topY =
                        cy (count - 1)
                in
                [ line
                    [ A.x1 (num (cx - 3.5))
                    , A.y1 (num topY)
                    , A.x2 (num (cx + 3.5))
                    , A.y2 (num topY)
                    , A.class "coin-pile__minus"
                    ]
                    []
                ]

            else
                []
    in
    coins ++ minus


{-| Coin pile beside reachable walk destinations whose path leaves a port by sea,
using the precomputed `seaCosts` map from `Game.Options`.
-}
viewStepFares : Layout -> Model -> List Int -> Dict.Dict Int Int -> Svg msg
viewStepFares lay game steps seaCosts =
    if List.isEmpty steps || Dict.isEmpty seaCosts then
        text ""

    else
        g [ A.class "step-fares" ]
            (List.filterMap
                (\id ->
                    case Dict.get id seaCosts of
                        Just cost ->
                            if cost > 0 then
                                Map.getNode id game.map
                                    |> Maybe.map
                                        (\n ->
                                            let
                                                ( x, y ) =
                                                    nodeXY lay n
                                            in
                                            g [] (coinPile x y game.map.scale (cost // 100))
                                        )

                            else
                                Nothing

                        Nothing ->
                            Nothing
                )
                steps
            )


{-| Dashed snare ring around the piece when trapped (requires rolling 1–2).
-}
viewTrapRing : Layout -> Model -> Int -> Svg msg
viewTrapRing lay game pieceAt =
    case game.trap of
        Nothing ->
            text ""

        Just _ ->
            case Map.getNode pieceAt game.map of
                Just n ->
                    let
                        ( x, y ) =
                            nodeXY lay n

                        r =
                            nodeRadius game.map n + 20 * game.map.scale
                    in
                    circle [ A.cx (num x), A.cy (num y), A.r (num r), A.class "trap-ring" ] []

                Nothing ->
                    text ""


viewFlyMode : Layout -> Model -> Config msg -> List Int -> Svg msg
viewFlyMode lay model config targets =
    if not config.flyMode then
        text ""

    else
        g [ A.class "flymode" ]
            (List.filterMap
                (\id ->
                    Map.getNode id model.map
                        |> Maybe.map
                            (\n ->
                                let
                                    ( x, y ) =
                                        nodeXY lay n

                                    k =
                                        model.map.scale

                                    pile =
                                        coinPile x y k (Game.airCost // 100)
                                in
                                g [ A.class "flymode__target" ]
                                    (circle [ A.cx (num x), A.cy (num y), A.r (num (nodeRadius model.map n + 14 * k)), A.class "node__fly" ] [] :: pile)
                            )
                )
                targets
            )


{-| Once the treasure is carried, the goal ports (the starts) glow with a
pulsing gold ring and the treasure chest, until it is delivered.
-}
viewGoal : Layout -> Model -> Svg msg
viewGoal lay model =
    if not model.hasTreasure || Game.isGameOver model then
        text ""

    else
        let
            s =
                pieceScale model.map
        in
        g [ A.class "goal" ]
            (Map.nodeList model.map
                |> List.filter (\n -> n.kind == Start)
                |> List.map
                    (\n ->
                        let
                            ( x, y ) =
                                nodeXY lay n
                        in
                        g []
                            [ circle [ A.cx (num x), A.cy (num y), A.r (num (40 * model.map.scale)), A.class "goal__ring" ] []
                            , art lay.artDir "coin-treasure.svg" (x - 24 * s) (y - 70 * s) (48 * s) (44 * s) [ A.class "art-piece goal__chest" ]
                            ]
                    )
            )


{-| The hot-air balloon, shown only during a flight. It starts at the
departure port and moves to the destination by a CSS transition. Art is
96x134 with the basket centre at (48, 119).
-}
viewBalloon : Layout -> Model -> Craft -> Maybe Flight -> Svg msg
viewBalloon lay model craft flight =
    case flight of
        Just f ->
            let
                spot id =
                    Map.getNode id model.map |> Maybe.map (nodeXY lay) |> Maybe.withDefault ( 0, 0 )
            in
            g
                [ A.class
                    (if f.launched then
                        "balloon balloon--flying"

                     else
                        "balloon"
                    )
                , translate
                    (spot
                        (if f.launched then
                            f.to

                         else
                            f.from
                        )
                    )
                ]
                (scaledBy (pieceScale model.map) [ art "" craft.flight -48 -119 96 134 [ A.class "art-piece art-balloon" ] ])

        Nothing ->
            text ""
