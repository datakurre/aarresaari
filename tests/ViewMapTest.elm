module ViewMapTest exposing (suite)

import Dict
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
                            && List.all (\n -> ViewMap.nodePoint l g.map n.id |> Maybe.map (\( nx, ny ) -> sqrt ((nx - x) ^ 2 + (ny - y) ^ 2) >= 0.2 * (radius + 14) / l.scale) |> Maybe.withDefault True) (Map.nodeList g.map)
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
                        [ t.name, t.className, t.coinBack, t.music.menu, t.music.mainLoop, t.music.treasureNear, t.music.tension, t.sfx.diceRoll, t.sfx.coinFlip, t.sfx.coinGain, t.sfx.pirates, t.sfx.balloon, t.sfx.winFanfare, t.craftArt, t.craftFlight, t.menuCoin, t.postcards ]

                    filled t =
                        List.all (String.isEmpty >> not) (ids t) && t.craftBob > 0
                in
                ( List.map filled Theme.all, List.map (\t -> Theme.byName t.name == t) Theme.all, List.map .name Theme.all )
                    |> Expect.equal ( [ True, True, True, True, True, True ], [ True, True, True, True, True, True ], [ "pirate", "moon", "christmas", "jungle", "martian", "subnautical" ] )
        , test "coin faces: each theme uses its renders and treasure-map art" <|
            \_ ->
                ( ( Theme.coinFace Theme.pirate Stone.Topaz
                  , Theme.coinFace Theme.moon Stone.Topaz
                  , Theme.coinFace Theme.christmas Stone.Topaz
                  )
                , ( Theme.coinFace Theme.christmas Stone.Pirates, Theme.coinFace Theme.christmas Stone.TreasureMap )
                )
                    |> Expect.equal
                        ( ( Just "../coins/faces/pirate-topaz.webp", Just "../coins/faces/moon-gold.webp", Just "../coins/faces/christmas-topaz.webp" )
                        , ( Just "../coins/faces/christmas-pirates.webp", Just "../themes/christmas/coin-treasuremap.svg" )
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
        , test "the cached board hulls match the hulls of the projected nodes" <|
            \_ ->
                List.concatMap
                    (\( seed, ( w, h ) ) ->
                        let
                            map =
                                (Game.init seed).map

                            lay =
                                layout w h

                            board =
                                ViewMap.boardFor lay map

                            direct lm =
                                lm.nodeIds
                                    |> List.filterMap (\id -> ViewMap.nodePoint lay map id)
                                    |> convexHull
                        in
                        List.map
                            (\lm ->
                                ( Dict.get lm.id board.hulls == Just (direct lm)
                                , Dict.get lm.id board.hullPoints
                                    == Just (direct lm |> List.map (\( x, y ) -> String.fromFloat x ++ "," ++ String.fromFloat y) |> String.join " ")
                                )
                            )
                            map.landmasses
                    )
                    [ ( 1, ( 1024, 768 ) ), ( 2, ( 360, 740 ) ), ( 3, ( 1280, 800 ) ) ]
                    |> List.all (\( a, b ) -> a && b)
                    |> Expect.equal True
        , test "syncBoard keeps a board for the same layout and map, and redoes it when either changes" <|
            \_ ->
                let
                    map3 =
                        (Game.init 3).map

                    map4 =
                        (Game.init 4).map

                    -- a marked board: only kept if syncBoard does not redo it
                    marked =
                        ViewMap.boardFor (layout 1024 768) map3 |> (\b -> { b | hullPoints = Dict.empty })
                in
                ( ViewMap.syncBoard (layout 1024 768) map3 marked == marked
                , ViewMap.syncBoard (layout 360 740) map3 marked == ViewMap.boardFor (layout 360 740) map3
                , ViewMap.syncBoard (layout 1024 768) map4 marked == ViewMap.boardFor (layout 1024 768) map4
                )
                    |> Expect.equal ( True, True, True )
        , test "syncOptions keeps the options of the same game and redoes them for a new state" <|
            \_ ->
                let
                    g =
                        Game.init 3

                    thrown =
                        Game.applyMove Throw g

                    -- a marked cache: only kept if syncOptions does not redo it
                    marked =
                        { game = g, moves = [] }
                in
                ( (Game.syncOptions g marked).moves
                , (Game.syncOptions thrown marked).moves == Game.moveOptions thrown
                , (Game.optionsFor g).moves == Game.moveOptions g
                )
                    |> Expect.equal ( [], True, True )
        , test "the die and tap moves from cached options are the die and tap moves" <|
            \_ ->
                List.range 1 6
                    |> List.concatMap (\seed -> [ Game.init seed, Game.applyMove Throw (Game.init seed) ])
                    |> List.all
                        (\g ->
                            (Main.dieMoveWith g (Game.moveOptions g) == dieMove g)
                                && List.all (\n -> Main.tapMoveWith (Game.moveOptions g) n.id == tapMove g n.id) (Map.nodeList g.map)
                        )
                    |> Expect.equal True
        , test "the app's cached board and options follow the game, the screen and the theme" <|
            \_ ->
                let
                    step msg m =
                        Tuple.first (Main.update msg m)

                    fresh m =
                        m.options.moves
                            == Game.moveOptions m.game
                            && m.board.map
                            == m.game.map
                            && m.board.layout
                            == (layout m.width m.height |> (\l -> { l | artDir = m.theme.artDir }))

                    start =
                        Main.initModel { seed = 3, width = 1024, height = 768, muted = True, theme = "pirate", scale = 2, postcards = [] }

                    states =
                        List.foldl (\msg acc -> step msg (List.head acc |> Maybe.withDefault start) :: acc)
                            [ start ]
                            [ Main.Resized 360 740
                            , Main.ChooseTheme "moon"
                            , Main.NewMap 7
                            , Main.Resized 1024 768
                            , Main.Play Throw
                            , Main.RollSettled
                            , Main.DragStart 50 700
                            , Main.DragMove 80 690
                            , Main.DragEnd 81 690
                            ]
                in
                List.map fresh states |> List.all identity |> Expect.equal True
        ]
