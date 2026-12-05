module ThemeTest exposing (suite)

import Expect
import Stone exposing (Stone(..))
import Test exposing (Test, describe, test)
import Theme exposing (Theme)


suite : Test
suite =
    describe "Theme"
        [ test "every registered theme has all required ids and paths" <|
            \_ ->
                Theme.all
                    |> List.all isComplete
                    |> Expect.equal True
        , test "the chooser registry contains the three themes once" <|
            \_ ->
                List.map .name Theme.all
                    |> Expect.equal [ "pirate", "moon", "christmas" ]
        , test "stored Christmas choice resolves to Joulusaari" <|
            \_ ->
                Theme.byName "christmas"
                    |> Expect.equal Theme.christmas
        , test "each theme maps every coin kind without an empty art path" <|
            \_ ->
                let
                    stones =
                        [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]

                    validFaces theme =
                        List.all
                            (\stone ->
                                Theme.coinFace theme stone
                                    |> Maybe.map (String.isEmpty >> not)
                                    |> Maybe.withDefault (theme.coinFaces == Nothing && stone /= TreasureMap)
                            )
                            stones
                in
                List.all validFaces Theme.all |> Expect.equal True
        , test "every Christmas coin face is a shipped file (see static/sw.js)" <|
            \_ ->
                [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> List.map (Theme.coinFace Theme.christmas)
                    |> Expect.equal
                        [ Just "../coins/faces/christmas-treasure.webp"
                        , Just "../coins/faces/christmas-ruby.webp"
                        , Just "../coins/faces/christmas-emerald.webp"
                        , Just "../coins/faces/christmas-topaz.webp"
                        , Just "../coins/faces/christmas-pirates.webp"
                        , Just "../themes/christmas/coin-treasuremap.svg"
                        , Just "../coins/faces/christmas-blank.webp"
                        ]
        ]


isComplete : Theme -> Bool
isComplete theme =
    let
        values =
            [ theme.name
            , theme.className
            , theme.coinBack
            , theme.music.menu
            , theme.music.mainLoop
            , theme.music.treasureNear
            , theme.music.tension
            , theme.sfx.diceRoll
            , theme.sfx.coinFlip
            , theme.sfx.coinGain
            , theme.sfx.pirates
            , theme.sfx.balloon
            , theme.sfx.winFanfare
            , theme.craftArt
            , theme.craftFlight
            , theme.menuCoin
            , theme.postcards
            ]
    in
    List.all (String.isEmpty >> not) values && theme.craftBob >= 0
