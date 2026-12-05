module MapTest exposing (suite)

import Dict
import Expect
import Map exposing (Kind(..), SpecialPlace(..), Transport(..))
import Set
import Test exposing (Test, describe, test)


seeds : List Int
seeds =
    List.range 1 40


allSeeds : (Map.Map -> Bool) -> Expect.Expectation
allSeeds check =
    seeds
        |> List.filter (\s -> not (check (Map.generate s)))
        |> Expect.equal []


{-| The map scales in half-steps, with their stop counts (the scale table in
`Map.densityFor`).
-}
scales : List { half : Int, stops : Int }
scales =
    [ { half = 2, stops = 23 }
    , { half = 3, stops = 15 }
    , { half = 4, stops = 11 }
    , { half = 5, stops = 9 }
    , { half = 6, stops = 8 }
    ]


{-| Seeds whose map at the scale fails the check.
-}
failingAt : Int -> (Map.Map -> Bool) -> List Int
failingAt half check =
    List.filter (\s -> not (check (Map.generateAt half s))) seeds


{-| A check over seeds 1..40 at every scale; failures are listed as
(half-steps, seed).
-}
everyScale : (Int -> Map.Map -> Bool) -> Expect.Expectation
everyScale check =
    scales
        |> List.concatMap (\sc -> List.map (\s -> ( sc.half, s )) (failingAt sc.half (check sc.half)))
        |> Expect.equal []


isStopEdge : Map.Map -> Map.Edge -> Bool
isStopEdge m e =
    case ( Map.getNode e.from m, Map.getNode e.to m ) of
        ( Just a, Just b ) ->
            Map.isStop a.kind && Map.isStop b.kind

        _ ->
            True


countKind : Kind -> Map.Map -> Int
countKind kind map =
    Map.nodeList map |> List.filter (\n -> n.kind == kind) |> List.length


suite : Test
suite =
    describe "Map"
        [ test "generation is deterministic per seed" <|
            \_ ->
                Map.generate 42 |> Expect.equal (Map.generate 42)
        , test "different seeds give different maps" <|
            \_ ->
                Map.generate 1 |> Expect.notEqual (Map.generate 2)
        , test "every node is reachable" <|
            \_ -> allSeeds Map.isConnected
        , test "every stone slot is reachable from Tortuga" <|
            \_ ->
                allSeeds
                    (\m ->
                        let
                            reach =
                                Map.reachableFrom Map.homeId m
                        in
                        List.all (\id -> Set.member id reach) (Map.stoneSlots m)
                    )
        , test "every stop but the two starts holds a coin, and no route dot does" <|
            \_ ->
                allSeeds
                    (\m ->
                        let
                            stops =
                                Map.nodeList m |> List.filter (\n -> Map.isStop n.kind && n.kind /= Start) |> List.map .id
                        in
                        List.sort (Map.stoneSlots m) == List.sort stops && not (List.member Map.homeId (Map.stoneSlots m))
                    )
        , test "no two stops are joined by a route" <|
            \_ ->
                allSeeds
                    (\m ->
                        List.all
                            (\e ->
                                case ( Map.getNode e.from m, Map.getNode e.to m ) of
                                    ( Just a, Just b ) ->
                                        not (Map.isStop a.kind && Map.isStop b.kind)

                                    _ ->
                                        False
                            )
                            m.edges
                    )
        , test "at most 4 islands plus the marooning islet" <|
            \_ -> allSeeds (\m -> List.length m.landmasses <= 5 && List.length m.landmasses >= 3)
        , test "no island is a sliver: drawn boxes are at most 2.2:1" <|
            \_ ->
                allSeeds
                    (\m ->
                        m.landmasses
                            |> List.all
                                (\lm ->
                                    let
                                        ns =
                                            List.filterMap (\id -> Map.getNode id m) lm.nodeIds

                                        span f =
                                            (List.maximum (List.map f ns) |> Maybe.withDefault 0) - (List.minimum (List.map f ns) |> Maybe.withDefault 0) + 78

                                        ( w, h ) =
                                            ( span .x, span .y )
                                    in
                                    max w h / min w h <= 2.2
                                )
                    )
        , test "node count is within 40..90" <|
            \_ ->
                allSeeds
                    (\m ->
                        let
                            n =
                                Dict.size m.nodes
                        in
                        n >= 40 && n <= 90
                    )
        , test "two starts, Tortuga is home, one of each special port" <|
            \_ ->
                allSeeds
                    (\m ->
                        (Map.startIds m == [ 0, 1 ])
                            && (Map.nodeName Map.homeId m == "Tortuga")
                            && (countKind (Special Bounty) m == 1)
                            && (countKind (Special TreasurePort) m == 1)
                            && (countKind (Special HurricaneCoast) m == 1)
                            && (countKind Island m == 1)
                            && (countKind RedDot m == 17)
                    )
        , test "positions are inside the 1000x700 space" <|
            \_ ->
                allSeeds
                    (\m ->
                        List.all (\n -> n.x >= 0 && n.x <= Map.width && n.y >= 0 && n.y <= Map.height) (Map.nodeList m)
                    )
        , test "the marooning islet has no land routes" <|
            \_ ->
                allSeeds
                    (\m ->
                        Map.nodeList m
                            |> List.filter (\n -> n.kind == Island)
                            |> List.all (\n -> List.isEmpty (Map.neighbours Land n.id m) && not (List.isEmpty (Map.neighbours Sea n.id m)))
                    )
        , test "edges only reference existing nodes" <|
            \_ ->
                allSeeds
                    (\m ->
                        List.all
                            (\e ->
                                case ( Map.getNode e.from m, Map.getNode e.to m ) of
                                    ( Just _, Just _ ) ->
                                        True

                                    _ ->
                                        False
                            )
                            m.edges
                    )
        , describe "map scale" scaleTests
        , test "every map has land and sea routes" <|
            \_ ->
                allSeeds
                    (\m ->
                        List.any (\e -> e.transport == Land) m.edges
                            && List.any (\e -> e.transport == Sea) m.edges
                    )
        ]


scaleTests : List Test
scaleTests =
    [ test "scale 1 is the plain map" <|
        \_ -> List.map (Map.generateAt 2) seeds |> Expect.equal (List.map Map.generate seeds)
    , test "every scale is deterministic per seed" <|
        \_ -> List.map (\sc -> Map.generateAt sc.half 7) scales |> Expect.equal (List.map (\sc -> Map.generateAt sc.half 7) scales)
    , test "scales differ" <|
        \_ -> Map.generateAt 4 7 |> Expect.notEqual (Map.generateAt 2 7)
    , test "the map records its scale" <|
        \_ -> List.map (\sc -> (Map.generateAt sc.half 3).scale) scales |> Expect.equal [ 1, 1.5, 2, 2.5, 3 ]
    , test "stop count per scale follows the table" <|
        \_ -> List.map (\sc -> Map.stopCountAt sc.half) scales |> Expect.equal (List.map .stops scales)
    , test "stops on the map per scale (swamp dots aside)" <|
        \_ ->
            everyScale
                (\half m ->
                    (Map.nodeList m |> List.filter (\n -> Map.isStop n.kind && n.kind /= Special Swamp) |> List.length) == Map.stopCountAt half
                )
    , test "out-of-range scales are scale 1" <|
        \_ -> ( Map.generateAt 0 5, Map.generateAt 9 5 ) |> Expect.equal ( Map.generate 5, Map.generate 5 )
    , test "every node is reachable, at every scale" <|
        \_ -> everyScale (\_ -> Map.isConnected)
    , test "every stone slot is reachable from Tortuga, at every scale" <|
        \_ ->
            everyScale
                (\_ m ->
                    let
                        reach =
                            Map.reachableFrom Map.homeId m
                    in
                    List.all (\id -> Set.member id reach) (Map.stoneSlots m)
                )
    , test "every stop but the starts holds a coin, at every scale" <|
        \_ ->
            everyScale
                (\_ m ->
                    let
                        stops =
                            Map.nodeList m |> List.filter (\n -> Map.isStop n.kind && n.kind /= Start) |> List.map .id
                    in
                    List.sort (Map.stoneSlots m) == List.sort stops && List.length (Map.stoneSlots m) >= 6
                )
    , test "no two stops are joined by a route, at every scale" <|
        \_ -> everyScale (\_ m -> not (List.any (isStopEdge m) m.edges))
    , test "landmasses: the islands plus the islet, at every scale" <|
        -- At 2.5x and 3x (two islands) an island seed can end up alone and
        -- become the islet, leaving one island and the islet.
        \_ ->
            everyScale
                (\half m ->
                    let
                        n =
                            List.length m.landmasses
                    in
                    if half >= 5 then
                        n >= 2 && n <= 3

                    else
                        n >= 3 && n <= 5
                )
    , test "no island is a sliver, at every scale (padding grows with the scale)" <|
        \_ ->
            everyScale
                (\_ m ->
                    m.landmasses
                        |> List.all
                            (\lm ->
                                let
                                    ns =
                                        List.filterMap (\id -> Map.getNode id m) lm.nodeIds

                                    span f =
                                        (List.maximum (List.map f ns) |> Maybe.withDefault 0) - (List.minimum (List.map f ns) |> Maybe.withDefault 0) + 78 * m.scale

                                    ( w, h ) =
                                        ( span .x, span .y )
                                in
                                max w h / min w h <= 2.2
                            )
                )
    , test "positions are inside the 1000x700 space, at every scale" <|
        \_ -> everyScale (\_ m -> List.all (\n -> n.x >= 0 && n.x <= Map.width && n.y >= 0 && n.y <= Map.height) (Map.nodeList m))
    , test "one of each special place, at every scale" <|
        \_ ->
            everyScale
                (\half m ->
                    (Map.startIds m == [ 0, 1 ])
                        && (countKind (Special Bounty) m == 1)
                        && (countKind (Special TreasurePort) m == 1)
                        && (countKind (Special HurricaneCoast) m == 1)
                        && (countKind Island m == 1)
                        && (countKind RedDot m == Map.stopCountAt half - 6)
                )
    , test "the islet has no land routes, at every scale" <|
        \_ ->
            everyScale
                (\_ m ->
                    Map.nodeList m
                        |> List.filter (\n -> n.kind == Island)
                        |> List.all (\n -> List.isEmpty (Map.neighbours Land n.id m) && not (List.isEmpty (Map.neighbours Sea n.id m)))
                )
    , test "land and sea routes, at every scale" <|
        \_ -> everyScale (\_ m -> List.any (\e -> e.transport == Land) m.edges && List.any (\e -> e.transport == Sea) m.edges)
    , test "larger scales have fewer nodes" <|
        \_ ->
            List.map (\sc -> List.sum (List.map (\s -> Dict.size (Map.generateAt sc.half s).nodes) seeds)) scales
                |> (\totals -> List.map2 (>) totals (List.drop 1 totals))
                |> Expect.equal [ True, True, True, True ]
    ]
