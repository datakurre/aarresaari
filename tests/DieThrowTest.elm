module DieThrowTest exposing (suite)

import Expect
import Game exposing (Move(..))
import Main exposing (Msg(..), dieKey)
import Test exposing (Test, describe, test)


start : Main.Model
start =
    Main.initModel { seed = 3, width = 1024, height = 768, muted = True, theme = "pirate", scale = 2, postcards = [], albums = [] }


run : List Msg -> Main.Model
run msgs =
    List.foldl (\msg m -> Tuple.first (Main.update msg m)) start msgs


threw : Main.Model -> Bool
threw m =
    m.rolling && m.game /= start.game


suite : Test
suite =
    describe "Throwing the die"
        [ test "a press that does not move (a click or tap) throws" <|
            \_ ->
                run [ DragStart 300 300, DragEnd 300 300 ]
                    |> threw
                    |> Expect.equal True
        , test "a drag released on the board throws" <|
            \_ ->
                run [ DragStart 300 300, DragMove 500 400, DragEnd 500 400 ]
                    |> threw
                    |> Expect.equal True
        , test "a drag released past the right and bottom edges still throws, from the clamped spot" <|
            \_ ->
                let
                    m =
                        run [ DragStart 300 300, DragMove 1500 1200, DragEnd 1600 1300 ]

                    inside =
                        case m.dieAt of
                            Just ( x, y ) ->
                                x > 0 && x < m.width && y > 0 && y < m.height

                            Nothing ->
                                False
                in
                ( threw m, inside ) |> Expect.equal ( True, True )
        , test "a drag released past the top-left corner still throws" <|
            \_ ->
                run [ DragStart 300 300, DragMove -50 -50, DragEnd -80 -60 ]
                    |> threw
                    |> Expect.equal True
        , test "Enter and Space on the die throw and keep the browser default from running" <|
            \_ ->
                ( dieKey (Just Throw) "Enter", dieKey (Just Throw) " " )
                    |> Expect.equal ( Just ( Play Throw, True ), Just ( Play Throw, True ) )
        , test "Enter and Space on a busy die do nothing, but Space still does not scroll" <|
            \_ ->
                ( dieKey Nothing "Enter", dieKey Nothing " " )
                    |> Expect.equal ( Just ( NoOp, True ), Just ( NoOp, True ) )
        , test "other keys (Tab) are left to the browser" <|
            \_ ->
                ( dieKey (Just Throw) "Tab", dieKey Nothing "Tab", dieKey (Just Throw) "a" )
                    |> Expect.equal ( Nothing, Nothing, Nothing )
        ]
