module MapTest exposing (suite)

import Dict
import Expect
import Map exposing (Kind(..), SpecialPlace(..), Transport(..))
import Set
import Test exposing (Test, describe, test)


seeds : List Int
seeds =
    List.range 1 40


{-| The seed a map was generated from (searched among `seeds`).
-}
seedOf : Map.Map -> Int
seedOf m =
    seeds |> List.filter (\s -> (Map.generate s).nodes == m.nodes) |> List.head |> Maybe.withDefault 1


allSeeds : (Map.Map -> Bool) -> Expect.Expectation
allSeeds check =
    seeds
        |> List.filter (\s -> not (check (Map.generate s)))
        |> Expect.equal []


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
        , test "every node but the two starts holds a coin" <|
            \_ ->
                allSeeds (\m -> List.length (Map.stoneSlots m) == Dict.size m.nodes - 2 && not (List.member Map.homeId (Map.stoneSlots m)))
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
        , test "every map style generates a connected map with the same graph" <|
            \_ ->
                allSeeds
                    (\m ->
                        let
                            lakes =
                                Map.generateWith Map.LandWithLakes (seedOf m)
                        in
                        Map.isConnected lakes
                            && (lakes.nodes == m.nodes)
                            && (lakes.edges == m.edges)
                            && not (List.isEmpty lakes.lakes)
                            && List.isEmpty m.lakes
                            && (lakes.style == Map.LandWithLakes)
                            && (m.style == Map.IslandsInSea)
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
        , test "edges only reference existing nodes and air links ports" <|
            \_ ->
                allSeeds
                    (\m ->
                        List.all
                            (\e ->
                                case ( Map.getNode e.from m, Map.getNode e.to m ) of
                                    ( Just a, Just b ) ->
                                        e.transport /= Air || (Map.isStop a.kind && Map.isStop b.kind)

                                    _ ->
                                        False
                            )
                            m.edges
                    )
        , test "every map has land and sea routes" <|
            \_ ->
                allSeeds
                    (\m ->
                        List.any (\e -> e.transport == Land) m.edges
                            && List.any (\e -> e.transport == Sea) m.edges
                    )
        ]
