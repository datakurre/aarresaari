module DiceTest exposing (suite)

import Dice
import Expect
import Test exposing (Test, describe, test)


suite : Test
suite =
    describe "Dice"
        [ test "each face shows as many pips as its value" <|
            \_ ->
                List.map (\v -> List.length (Dice.pips v)) (List.range 1 6)
                    |> Expect.equal [ 1, 2, 3, 4, 5, 6 ]
        , test "values outside 1..6 are clamped" <|
            \_ ->
                [ List.length (Dice.pips 0), List.length (Dice.pips 9) ]
                    |> Expect.equal [ 1, 6 ]
        , test "pips sit on the 25/50/75 grid" <|
            \_ ->
                List.concatMap Dice.pips (List.range 1 6)
                    |> List.all (\( x, y ) -> List.member x [ 25, 50, 75 ] && List.member y [ 25, 50, 75 ])
                    |> Expect.equal True
        , test "every face has its own cube turn" <|
            \_ ->
                List.map Dice.faceTurn (List.range 1 6)
                    |> List.foldl
                        (\t acc ->
                            if List.member t acc then
                                acc

                            else
                                t :: acc
                        )
                        []
                    |> List.length
                    |> Expect.equal 6
        ]
