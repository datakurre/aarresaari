module ViewMapTest exposing (suite)

import Dict
import Expect
import Game exposing (Move(..), Phase(..))
import Main exposing (dieMove, musicFor, tapMove)
import Map exposing (Transport(..))
import Postcard exposing (Event(..))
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
                        { game = g, moves = [], seaCosts = Dict.empty, sailTargets = [] }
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
                        Main.initModel { seed = 3, width = 1024, height = 768, muted = True, theme = "pirate", scale = 2, postcards = [], albums = [] }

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
        , stampTests
        ]


{-| Half the die in CSS pixels, as `Main` sizes it.
-}
dieHalf : Float -> Float -> Float
dieHalf w h =
    clamp 56 108 (0.3 * min w h) / 2


screens : List ( Float, Float )
screens =
    [ ( 360, 740 ), ( 740, 360 ), ( 1024, 768 ) ]


{-| More screen shapes: phones both ways, tablets, desktops.
-}
moreScreens : List ( Float, Float )
moreScreens =
    [ ( 320, 568 ), ( 568, 320 ), ( 390, 844 ), ( 844, 390 ), ( 412, 915 ), ( 915, 412 ), ( 768, 1024 ), ( 1024, 1366 ), ( 1280, 800 ), ( 1920, 1080 ) ]


stampsAt : ( Float, Float ) -> Int -> List ( Float, Float )
stampsAt ( w, h ) count =
    ViewMap.stampSlots (layout w h) (dieHalf w h) count


{-| A stamp's footprint as a rectangle around its centre.
-}
footprint : ( Float, Float ) -> ViewMap.Rect
footprint ( x, y ) =
    let
        ( fw, fh ) =
            ViewMap.stampFootprint
    in
    { x = x - fw / 2, y = y - fh / 2, w = fw, h = fh }


overlaps : ViewMap.Rect -> ViewMap.Rect -> Bool
overlaps a b =
    a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h


{-| Whether a rectangle touches a coin of radius `r` at `( cx, cy )`.
-}
onCoin : Float -> ( Float, Float ) -> ViewMap.Rect -> Bool
onCoin r ( cx, cy ) a =
    let
        nx =
            clamp a.x (a.x + a.w) cx

        ny =
            clamp a.y (a.y + a.h) cy
    in
    (nx - cx) ^ 2 + (ny - cy) ^ 2 < r * r


{-| The distances between neighbouring stamp centres.
-}
steps : List ( Float, Float ) -> List Float
steps points =
    List.map2 (\( ax, ay ) ( bx, by ) -> sqrt ((bx - ax) ^ 2 + (by - ay) ^ 2)) points (List.drop 1 points)


everyCount : List Int
everyCount =
    List.range 0 19


stampTests : Test
stampTests =
    describe "postcard stamps on the border"
        [ test "every album size fits: one place per stamp, inside the screen" <|
            \_ ->
                (screens ++ moreScreens)
                    |> List.concatMap
                        (\( w, h ) ->
                            let
                                vb =
                                    (layout w h).viewBox
                            in
                            List.filter
                                (\n ->
                                    let
                                        points =
                                            stampsAt ( w, h ) n
                                    in
                                    List.length points
                                        /= n
                                        || List.any
                                            (\p ->
                                                let
                                                    f =
                                                        footprint p
                                                in
                                                f.x < vb.x || f.y < vb.y || f.x + f.w > vb.x + vb.w || f.y + f.h > vb.y + vb.h
                                            )
                                            points
                                )
                                everyCount
                                |> List.map (\n -> ( w, h, n ))
                        )
                    |> Expect.equal []
        , test "stamp centres are never closer than 10 units (a long album fans out)" <|
            \_ ->
                (screens ++ moreScreens)
                    |> List.concatMap (\screen -> List.concatMap (stampsAt screen >> steps) everyCount)
                    |> List.filter (\d -> d < 10 - 1.0e-9)
                    |> Expect.equal []
        , test "a short album lies side by side without overlapping" <|
            \_ ->
                screens
                    |> List.concatMap
                        (\screen ->
                            List.range 0 5
                                |> List.concatMap
                                    (\n ->
                                        let
                                            fs =
                                                List.map footprint (stampsAt screen n)
                                        in
                                        List.map2 overlaps fs (List.drop 1 fs)
                                    )
                        )
                    |> List.any identity
                    |> Expect.equal False
        , test "the full album fans out, and is a single row" <|
            \_ ->
                screens
                    |> List.map
                        (\screen ->
                            let
                                points =
                                    stampsAt screen 19

                                ( xs, ys ) =
                                    List.unzip points

                                flat values =
                                    List.maximum values == List.minimum values
                            in
                            flat xs || flat ys
                        )
                    |> Expect.equal [ True, True, True ]
        , test "stamps never sit on a coin slot, whatever the coin count" <|
            \_ ->
                (screens ++ moreScreens)
                    |> List.concatMap
                        (\( w, h ) ->
                            let
                                coins =
                                    ViewMap.slotPositions (layout w h) 80
                            in
                            stampsAt ( w, h ) 19
                                |> List.filter (\p -> List.any (\c -> onCoin (16 + 1) c (footprint p)) coins)
                                |> List.map (\p -> ( w, h, p ))
                        )
                    |> Expect.equal []
        , test "stamps never sit on the die's dock, the mute corner or the purse" <|
            \_ ->
                (screens ++ moreScreens)
                    |> List.concatMap
                        (\( w, h ) ->
                            let
                                zones =
                                    ViewMap.borderZones (layout w h) (dieHalf w h)
                            in
                            List.concatMap (stampsAt ( w, h )) everyCount
                                |> List.filter (\p -> List.any (overlaps (footprint p)) [ zones.dock, zones.mute, zones.purse ])
                                |> List.map (\p -> ( w, h, p ))
                        )
                    |> Expect.equal []
        , test "where the strip has room, the stamps keep clear of the resting die too" <|
            \_ ->
                [ ( 740, 360 ), ( 844, 390 ), ( 1024, 768 ) ]
                    |> List.concatMap
                        (\( w, h ) ->
                            let
                                zones =
                                    ViewMap.borderZones (layout w h) (dieHalf w h)
                            in
                            stampsAt ( w, h ) 19 |> List.filter (\p -> overlaps (footprint p) zones.die)
                        )
                    |> Expect.equal []
        , test "the stamps go on the die's side: bottom (portrait phone), left (landscape phone), bottom band (desktop)" <|
            \_ ->
                let
                    side ( w, h ) =
                        let
                            vb =
                                (layout w h).viewBox

                            ( x, y ) =
                                stampsAt ( w, h ) 1 |> List.head |> Maybe.withDefault ( 0, 0 )
                        in
                        ( x < vb.x + vb.w / 2, y > vb.y + vb.h / 2 )
                in
                List.map side screens |> Expect.equal [ ( True, True ), ( True, False ), ( True, True ) ]
        , test "a tilted stamp with its shadow takes a little over 30x22 units" <|
            \_ ->
                ViewMap.stampFootprint |> Expect.equal ( 34, 27 )
        , test "the perforated outline: a closed path with a semicircle bite every 4 units on each edge" <|
            \_ ->
                let
                    path =
                        ViewMap.stampPerforation 30 22 1.3 4
                in
                ( ( String.startsWith "M0 0" path, String.endsWith "Z" path )
                , List.length (String.indexes "A" path)
                , String.contains "L1.7 0 A1.3 1.3 0 0 0 4.3 0" path
                )
                    |> Expect.equal ( ( True, True ), 2 * (7 + 5), True )
        , test "the album lasts across games; a stamp opens only when the game is idle and no card waits" <|
            \_ ->
                let
                    step msg m =
                        Tuple.first (Main.update msg m)

                    start =
                        Main.initModel
                            { seed = 3
                            , width = 1024
                            , height = 768
                            , muted = True
                            , theme = "pirate"
                            , scale = 2
                            , postcards = []
                            , albums = [ { theme = "pirate", json = "[\"ruby-haul\",\"mutiny\"]" }, { theme = "moon", json = "{broken" }, { theme = "nope", json = "[\"mutiny\"]" } ]
                            }

                    opened =
                        step (Main.OpenStamp "mutiny") start

                    busyOpen =
                        step (Main.OpenStamp "mutiny") { start | rolling = True }

                    notInAlbum =
                        step (Main.OpenStamp "marooned") start

                    newMap =
                        step (Main.NewMap 9) start
                in
                ( ( Dict.toList start.albums, opened.viewing, busyOpen.viewing )
                , ( notInAlbum.viewing, Dict.get "pirate" newMap.albums )
                , ( (step (Main.StepAlbum 1) opened).viewing, (step Main.CloseAlbum opened).viewing )
                )
                    |> Expect.equal
                        ( ( [ ( "pirate", [ RubyHaul, Mutiny ] ) ], Just Mutiny, Nothing )
                        , ( Nothing, Just [ RubyHaul, Mutiny ] )
                        , ( Just RubyHaul, Nothing )
                        )
        , test "closing a shown card earns its stamp in the active theme's album" <|
            \_ ->
                let
                    step msg m =
                        Tuple.first (Main.update msg m)

                    start =
                        Main.initModel { seed = 3, width = 1024, height = 768, muted = True, theme = "moon", scale = 2, postcards = [], albums = [] }

                    withCard =
                        { start | postcards = Postcard.newDeck 1 |> Postcard.add (\e -> [ Postcard.slug e ]) [ Marooned ] |> Postcard.reveal }

                    unshown =
                        step Main.DismissPostcard withCard

                    shown =
                        withCard |> step Main.PostcardLoaded |> step Main.DismissPostcard
                in
                ( Dict.toList unshown.albums, Dict.toList shown.albums, shown.freshStamp )
                    |> Expect.equal ( [], [ ( "moon", [ Marooned ] ) ], Just Marooned )
        , test "broke player at a sea port can enter sailMode and SailTo a sea target for free" <|
            \_ ->
                let
                    step msg m =
                        Tuple.first (Main.update msg m)

                    start =
                        Main.initModel { seed = 3, width = 1024, height = 768, muted = True, theme = "pirate", scale = 2, postcards = [], albums = [] }

                    seaPortId =
                        Map.nodeList start.game.map
                            |> List.filter (\n -> Map.isStop n.kind && not (List.isEmpty (Map.neighbours Sea n.id start.game.map)))
                            |> List.head
                            |> Maybe.map .id
                            |> Maybe.withDefault 0

                    g0 =
                        start.game

                    brokeAtPort =
                        { start | game = { g0 | position = seaPortId, money = 0, stones = Dict.empty } } |> step Main.ExitFly

                    inSail =
                        step Main.EnterSail brokeAtPort

                    target =
                        List.head inSail.options.sailTargets |> Maybe.withDefault -1

                    sailed =
                        inSail
                            |> step (Main.SailTo target)
                            |> step Main.WalkTick
                            |> step Main.WalkTick
                in
                ( not (List.isEmpty inSail.options.sailTargets)
                , inSail.sailMode
                , ( sailed.sailMode, sailed.game.position == target, sailed.game.money )
                )
                    |> Expect.equal ( True, True, ( False, True, 0 ) )
        , test "a move turning a coin with an event postcard shows the postcard before flipping the coin" <|
            \_ ->
                let
                    step msg m =
                        Tuple.first (Main.update msg m)

                    finishWalk n m =
                        if n <= 0 || m.walkAnim == Nothing then
                            m

                        else
                            finishWalk (n - 1) (step Main.WalkTick m)

                    start =
                        Main.initModel
                            { seed = 3
                            , width = 1024
                            , height = 768
                            , muted = True
                            , theme = "pirate"
                            , scale = 2
                            , postcards = [ "postcards/pirate/ruby-haul-landscape.webp" ]
                            , albums = []
                            }

                    g0 =
                        start.game

                    walking =
                        { g0 | phase = Walking { roll = Just 4, remaining = 4, transport = Nothing, path = [ g0.position ] } }

                    target =
                        Game.destinations walking
                            |> List.filter (\id -> Map.getNode id walking.map |> Maybe.map (\n -> n.kind == Map.RedDot) |> Maybe.withDefault False)
                            |> List.head
                            |> Maybe.withDefault -1

                    readyGame =
                        { walking | stones = Dict.insert target Stone.Ruby walking.stones }

                    arrived =
                        { start | game = readyGame }
                            |> Main.update (Main.Play (WalkTo target))
                            |> Tuple.first
                            |> finishWalk 12

                    opened =
                        arrived
                            |> step Main.RevealPostcard
                            |> step Main.PostcardLoaded

                    dismissed =
                        step Main.DismissPostcard opened
                in
                { arrivedFlip = arrived.flipping
                , arrivedPending = arrived.pendingCoin /= Nothing
                , arrivedQueue = List.map .event arrived.postcards.queue
                , boardTurnedWhilePending = Dict.member target arrived.boardRender.game.turned
                , boardCollectedWhilePending = List.member target arrived.boardRender.game.collected
                , boardMoneyHeld = arrived.boardRender.game.money == start.game.money
                , showingEvent = Maybe.map .event opened.postcards.showing
                , flipWhileOpen = opened.flipping
                , boardCollectedWhileOpen = List.member target opened.boardRender.game.collected
                , afterDismissShowing = dismissed.postcards.showing
                , afterDismissPending = dismissed.pendingCoin == Nothing
                , afterDismissFlip = dismissed.flipping
                , afterDismissCollected = List.member target dismissed.boardRender.game.collected
                , afterDismissPaid = dismissed.boardRender.game.money > start.game.money
                }
                    |> Expect.equal
                        { arrivedFlip = Nothing
                        , arrivedPending = True
                        , arrivedQueue = [ RubyHaul ]
                        , boardTurnedWhilePending = False
                        , boardCollectedWhilePending = False
                        , boardMoneyHeld = True
                        , showingEvent = Just RubyHaul
                        , flipWhileOpen = Nothing
                        , boardCollectedWhileOpen = False
                        , afterDismissShowing = Nothing
                        , afterDismissPending = True
                        , afterDismissFlip = Just target
                        , afterDismissCollected = True
                        , afterDismissPaid = True
                        }
        , test "failing to load a move's postcard still releases the pending coin flip" <|
            \_ ->
                let
                    step msg m =
                        Tuple.first (Main.update msg m)

                    finishWalk n m =
                        if n <= 0 || m.walkAnim == Nothing then
                            m

                        else
                            finishWalk (n - 1) (step Main.WalkTick m)

                    start =
                        Main.initModel
                            { seed = 3
                            , width = 1024
                            , height = 768
                            , muted = True
                            , theme = "pirate"
                            , scale = 2
                            , postcards = [ "postcards/pirate/ruby-haul-landscape.webp" ]
                            , albums = []
                            }

                    g0 =
                        start.game

                    walking =
                        { g0 | phase = Walking { roll = Just 4, remaining = 4, transport = Nothing, path = [ g0.position ] } }

                    target =
                        Game.destinations walking
                            |> List.filter (\id -> Map.getNode id walking.map |> Maybe.map (\n -> n.kind == Map.RedDot) |> Maybe.withDefault False)
                            |> List.head
                            |> Maybe.withDefault -1

                    readyGame =
                        { walking | stones = Dict.insert target Stone.Ruby walking.stones }

                    failed =
                        { start | game = readyGame }
                            |> step (Main.Play (WalkTo target))
                            |> finishWalk 12
                            |> step Main.RevealPostcard
                            |> step Main.PostcardFailed
                in
                ( failed.postcards.showing, failed.pendingCoin == Nothing, failed.flipping )
                    |> Expect.equal ( Nothing, True, Just target )
        , test "a move turning a coin with no queued postcard flips the coin immediately" <|
            \_ ->
                let
                    step msg m =
                        Tuple.first (Main.update msg m)

                    finishWalk n m =
                        if n <= 0 || m.walkAnim == Nothing then
                            m

                        else
                            finishWalk (n - 1) (step Main.WalkTick m)

                    start =
                        Main.initModel
                            { seed = 3
                            , width = 1024
                            , height = 768
                            , muted = True
                            , theme = "pirate"
                            , scale = 2
                            , postcards = []
                            , albums = []
                            }

                    g0 =
                        start.game

                    walking =
                        { g0 | phase = Walking { roll = Just 4, remaining = 4, transport = Nothing, path = [ g0.position ] } }

                    target =
                        Game.destinations walking
                            |> List.filter (\id -> Map.getNode id walking.map |> Maybe.map (\n -> n.kind == Map.RedDot) |> Maybe.withDefault False)
                            |> List.head
                            |> Maybe.withDefault -1

                    readyGame =
                        { walking | stones = Dict.insert target Stone.Ruby walking.stones }

                    arrived =
                        { start | game = readyGame }
                            |> step (Main.Play (WalkTo target))
                            |> finishWalk 12
                in
                ( arrived.pendingCoin == Nothing, arrived.flipping, List.member target arrived.boardRender.game.collected )
                    |> Expect.equal ( True, Just target, True )
        ]
