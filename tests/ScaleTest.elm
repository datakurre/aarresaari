module ScaleTest exposing (suite)

import Expect
import Main
import Test exposing (Test, describe, test)


suite : Test
suite =
    describe "Map scale menu"
        [ test "the arrows step through the scales and wrap round" <|
            \_ ->
                [ Main.nextScale 2 "ArrowRight"
                , Main.nextScale 6 "ArrowRight"
                , Main.nextScale 4 "ArrowDown"
                , Main.nextScale 2 "ArrowLeft"
                , Main.nextScale 5 "ArrowUp"
                ]
                    |> Expect.equal [ Just 3, Just 2, Just 5, Just 6, Just 4 ]
        , test "Home and End jump to the ends" <|
            \_ -> ( Main.nextScale 4 "Home", Main.nextScale 3 "End" ) |> Expect.equal ( Just 2, Just 6 )
        , test "other keys pick nothing" <|
            \_ -> List.map (Main.nextScale 3) [ "Tab", "Enter", " ", "a" ] |> Expect.equal [ Nothing, Nothing, Nothing, Nothing ]
        , test "a bad flag value is scale 1" <|
            \_ -> List.map Main.validScale [ -1, 0, 1, 2, 4, 6, 7, 99 ] |> Expect.equal [ 2, 2, 2, 2, 4, 6, 2, 2 ]
        , test "five scales, 1x to 3x" <|
            \_ -> List.map Tuple.first Main.scaleChoices |> Expect.equal [ 2, 3, 4, 5, 6 ]
        , test "the flags' scale sets the model's map scale" <|
            \_ ->
                List.map (\s -> (Main.initModel { seed = 3, width = 1024, height = 768, muted = True, theme = "pirate", scale = s, postcards = [], albums = [] }).mapScale) [ 2, 5, 0 ]
                    |> Expect.equal [ 2, 5, 2 ]
        , test "a larger scale starts a smaller map" <|
            \_ ->
                let
                    nodes s =
                        List.length (Main.initModel { seed = 3, width = 1024, height = 768, muted = True, theme = "pirate", scale = s, postcards = [], albums = [] }).game.map.edges
                in
                (nodes 6 < nodes 2) |> Expect.equal True
        ]
