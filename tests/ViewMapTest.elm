module ViewMapTest exposing (suite)

import Expect
import Game exposing (Move(..), Phase(..))
import Main exposing (dieMove, musicFor, tapMove)
import Map exposing (Transport(..))
import Stone
import Test exposing (Test, describe, test)
import Theme
import View.Map as ViewMap exposing (convexHull, freeSpot, hitRadii, islandArt, layout)


suite : Test
suite =
    describe "UI helpers"
        [ test "hull drops interior points" <|
            \_ ->
                convexHull [ ( 0, 0 ), ( 10, 0 ), ( 10, 10 ), ( 0, 10 ), ( 5, 5 ) ]
                    |> List.length
                    |> Expect.equal 4
        , test "hull of two points is kept" <|
            \_ ->
                convexHull [ ( 0, 0 ), ( 1, 1 ) ] |> Expect.equal [ ( 0, 0 ), ( 1, 1 ) ]
        , test "hit radii are 30..60 and never overlap more than needed" <|
            \_ ->
                hitRadii [ ( 0, 0 ), ( 80, 0 ), ( 500, 500 ) ] |> Expect.equal [ 40, 40, 60 ]
        , test "portrait phones get the rotated map" <|
            \_ -> (layout 360 740).rotated |> Expect.equal True
        , test "landscape tablets keep the map upright" <|
            \_ -> (layout 1024 768).rotated |> Expect.equal False
        , test "the viewBox has the viewport's aspect ratio (sea to the edges, no bands)" <|
            \_ ->
                let
                    l =
                        layout 1280 800
                in
                (l.viewBox.w / l.viewBox.h) |> Expect.within (Expect.Absolute 0.0001) (1280 / 800)
        , test "a wide landscape screen stretches the board to fill it (at most 1.5x), never squeezes it" <|
            \_ ->
                let
                    wide =
                        layout 844 390

                    square =
                        layout 1024 768
                in
                ( ( wide.stretchX > 1.2, wide.stretchX <= 1.5, abs (wide.stretchY - 1) < 1.0e-9 ), ( square.stretchX >= 1, square.stretchY >= 1 ) )
                    |> Expect.equal ( ( True, True, True ), ( True, True ) )
        , test "a board point survives a turn of the screen (pixel -> board -> pixel)" <|
            \_ ->
                let
                    land =
                        layout 844 390

                    portrait =
                        layout 390 844

                    there =
                        ViewMap.boardToPixel portrait (ViewMap.pixelToBoard land ( 300, 200 ))

                    back =
                        ViewMap.boardToPixel land (ViewMap.pixelToBoard portrait there)
                in
                ( abs (Tuple.first back - 300) < 1.0e-6, abs (Tuple.second back - 200) < 1.0e-6 ) |> Expect.equal ( True, True )
        , test "the drawing is centred and fits inside the viewBox" <|
            \_ ->
                let
                    l =
                        layout 1024 768
                in
                ( l.viewBox.x <= 0 && l.viewBox.y <= 0, l.viewBox.x + l.viewBox.w >= 1000 && l.viewBox.y + l.viewBox.h >= 700 )
                    |> Expect.equal ( True, True )
        , test "the die's free sea spot keeps clear of every node" <|
            \_ ->
                let
                    g =
                        Game.init 3

                    l =
                        layout 1024 768

                    ( x, y ) =
                        freeSpot l g.map [] 54 ( 0, 768 )

                    need =
                        (54 + 14) / l.scale
                in
                Map.nodeList g.map
                    |> List.all (\n -> sqrt ((n.x - x) ^ 2 + (n.y - y) ^ 2) >= need)
                    |> Expect.equal True
        , test "the die's free sea spot is off the islands" <|
            \_ ->
                List.range 1 10
                    |> List.all
                        (\seed ->
                            let
                                g =
                                    Game.init seed

                                l =
                                    layout 1024 768

                                spot =
                                    freeSpot l g.map [] 54 ( 0, 768 )
                            in
                            g.map.landmasses
                                |> List.all
                                    (\lm ->
                                        let
                                            hull =
                                                lm.nodeIds |> List.filterMap (\id -> Map.getNode id g.map) |> List.map (\n -> ( n.x, n.y )) |> convexHull
                                        in
                                        ViewMap.hullDistance hull spot >= 39
                                    )
                        )
                    |> Expect.equal True
        , test "island art follows the hull shape: compact islands get the sandbar, wide ones palms or rocks" <|
            \_ ->
                ( islandArt 3 1.1 6, List.member (islandArt 3 2.0 6) [ "island-palm.svg", "island-rocky.svg" ], islandArt 8 1.8 14 == islandArt 8 1.8 14 )
                    |> Expect.equal ( "island-small.svg", True, True )
        , test "island art is scaled uniformly and covers the island box" <|
            \_ ->
                [ ( 300, 120 ), ( 140, 260 ), ( 200, 200 ) ]
                    |> List.all
                        (\( w, h ) ->
                            let
                                ( artW, artH ) =
                                    ViewMap.islandArtSize "island-palm.svg"

                                k =
                                    ViewMap.artCover ( artW, artH ) ( w, h )
                            in
                            -- one factor for both sides, and the box is covered
                            abs ((artW * k) / (artH * k) - artW / artH) < 1.0e-9 && artW * k >= w - 1.0e-9 && artH * k >= h - 1.0e-9
                        )
                    |> Expect.equal True
        , test "a thrown die lands on open sea inside the board (off every shore, clear of nodes)" <|
            \_ ->
                List.all
                    (\( ( w, h ), seed ) ->
                        let
                            g =
                                Game.init seed

                            l =
                                layout w h

                            radius =
                                76

                            ( x, y ) =
                                ViewMap.landingSpot l g.map [] radius ( w / 2, h / 2 ) seed

                            ( px, py ) =
                                ViewMap.toPixels l ( x, y )

                            hulls =
                                g.map.landmasses
                                    |> List.map (\lm -> lm.nodeIds |> List.filterMap (\id -> Map.getNode id g.map) |> List.map (ViewMap.nodePoint l g.map << .id) |> List.filterMap identity |> convexHull)
                        in
                        (px >= 0 && py >= 0 && px <= w && py <= h)
                            && List.all (\hull -> ViewMap.hullDistance hull ( x, y ) > 39) hulls
                            && List.all (\n -> ViewMap.nodePoint l g.map n.id |> Maybe.map (\( nx, ny ) -> sqrt ((nx - x) ^ 2 + (ny - y) ^ 2) >= 0.3 * (radius + 14) / l.scale) |> Maybe.withDefault True) (Map.nodeList g.map)
                    )
                    [ ( ( 1024, 768 ), 1 ), ( ( 1024, 768 ), 2 ), ( ( 1024, 768 ), 3 ), ( ( 360, 740 ), 1 ), ( ( 360, 740 ), 4 ) ]
                    |> Expect.equal True
        , test "the pirate theme plays the shanty march in play and the shanty chorus at the end" <|
            \_ ->
                let
                    g =
                        Game.init 3
                in
                ( musicFor Theme.pirate g, musicFor Theme.pirate { g | phase = Won } ) |> Expect.equal ( "music-shanty-march", "music-shanty-chorus" )
        , test "over whole games, every walk ends within the roll" <|
            \_ ->
                let
                    walkOut g _ =
                        case Game.destinations g of
                            d :: _ ->
                                ( Game.applyMove (WalkTo d) g, List.length (Game.destinationPath g d |> Maybe.withDefault []) - 1 )

                            [] ->
                                ( g, 0 )

                    play turns g bad =
                        if turns <= 0 || Game.isGameOver g then
                            bad

                        else
                            case dieMove g of
                                Just Throw ->
                                    let
                                        thrown =
                                            Game.applyMove Throw g

                                        ( after, n ) =
                                            walkOut thrown 0
                                    in
                                    let
                                        roll =
                                            Maybe.withDefault 0 thrown.lastRoll
                                    in
                                    play (turns - 1)
                                        after
                                        (if n < 1 || n > roll then
                                            ( roll, n, g.money ) :: bad

                                         else
                                            bad
                                        )

                                Just other ->
                                    play (turns - 1) (Game.applyMove other g) bad

                                Nothing ->
                                    bad
                in
                List.range 1 10
                    |> List.concatMap (\seed -> play 60 (Game.init seed) [])
                    |> Expect.equal []
        , test "every theme record has the same keys, all filled" <|
            \_ ->
                let
                    -- every field of the Theme record (the shared type makes the key sets identical)
                    ids t =
                        [ t.name, t.className, t.coinBack, t.music.menu, t.music.mainLoop, t.music.treasureNear, t.music.tension, t.sfx.diceRoll, t.sfx.coinFlip, t.sfx.coinGain, t.sfx.pirates, t.sfx.balloon, t.sfx.winFanfare, t.craftArt, t.craftFlight ]

                    filled t =
                        List.all (String.isEmpty >> not) (ids t) && t.craftBob > 0
                in
                ( List.map filled Theme.all, List.map (\t -> Theme.byName t.name == t) Theme.all, List.map .name Theme.all )
                    |> Expect.equal ( [ True, True ], [ True, True ], [ "pirate", "moon" ] )
        , test "coin faces: pirate and moon use their renders (moon topaz is gold), the treasure map its own face" <|
            \_ ->
                ( ( Theme.coinFace Theme.pirate Stone.Topaz, Theme.coinFace Theme.moon Stone.Topaz )
                , ( Theme.coinFace Theme.moon Stone.Pirates, Theme.coinFace Theme.moon Stone.TreasureMap )
                )
                    |> Expect.equal
                        ( ( Just "../coins/faces/pirate-topaz.webp", Just "../coins/faces/moon-gold.webp" )
                        , ( Just "../coins/faces/moon-pirates.webp", Just "../themes/moon/coin-treasuremap.svg" )
                        )
        , test "the die throws at the start of a game" <|
            \_ -> dieMove (Game.init 3) |> Expect.equal (Just Throw)
        , test "during a walk the die and the own node do nothing" <|
            \_ ->
                let
                    g =
                        Game.applyMove Throw (Game.init 3)
                in
                ( dieMove g, tapMove g g.position ) |> Expect.equal ( Nothing, Nothing )
        , test "tapping a highlighted destination walks to it" <|
            \_ ->
                let
                    g =
                        Game.applyMove Throw (Game.init 3)

                    step =
                        Game.destinations g |> List.head |> Maybe.withDefault -1
                in
                tapMove g step |> Expect.equal (Just (WalkTo step))
        , test "tapping an unrelated node does nothing" <|
            \_ -> tapMove (Game.init 3) 40 |> Expect.equal Nothing
        ]
