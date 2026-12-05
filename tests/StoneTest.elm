module StoneTest exposing (suite)

import Expect
import Stone exposing (Effect(..), Stone(..))
import Test exposing (Test, describe, test)


suite : Test
suite =
    describe "Stone"
        [ test "box holds 33 stones, 30 are placed" <|
            \_ ->
                ( List.length Stone.fullSet, List.length Stone.placed )
                    |> Expect.equal ( 33, 30 )
        , test "counts per kind follow the rulebook" <|
            \_ ->
                List.map (\s -> Stone.count s Stone.fullSet) [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> Expect.equal [ 1, 2, 3, 4, 3, 5, 15 ]
        , test "coin mix scales to the slot count with one Treasure" <|
            \_ ->
                let
                    coins =
                        Stone.forSlots 75
                in
                ( List.length coins, List.map (\s -> Stone.count s coins) [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap ] )
                    |> Expect.equal ( 75, [ 1, 5, 8, 10, 8, 13 ] )
        , test "six slots hold one of every kind but the blank" <|
            \_ ->
                List.map (\s -> Stone.count s (Stone.forSlots 6)) [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> Expect.equal [ 1, 1, 1, 1, 1, 1, 0 ]
        , test "small maps keep one of every valuable kind" <|
            \_ ->
                List.range 6 20
                    |> List.filter (\n -> List.any (\s -> Stone.count s (Stone.forSlots n) < 1) [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap ])
                    |> Expect.equal []
        , test "the scale-1 mix (21 slots) is unchanged" <|
            \_ ->
                let
                    coins =
                        Stone.forSlots 21
                in
                ( List.length coins, List.map (\s -> Stone.count s coins) [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ] )
                    |> Expect.equal ( 21, [ 1, 1, 2, 3, 2, 4, 8 ] )
        , test "coin mix never exceeds the slot count" <|
            \_ ->
                List.map (Stone.forSlots >> List.length) [ 0, 5, 30, 90 ] |> Expect.equal [ 0, 5, 30, 90 ]
        , test "effects" <|
            \_ ->
                List.map Stone.effect [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> Expect.equal [ FindTreasure, GainMoney 1000, GainMoney 500, GainMoney 300, LoseAllMoney, Clue, NoEffect ]
        , test "gems" <|
            \_ ->
                List.filter Stone.isGem [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> Expect.equal [ Ruby, Emerald, Topaz ]
        ]
