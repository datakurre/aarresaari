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
        , test "the chooser registry contains the six themes once" <|
            \_ ->
                List.map .name Theme.all
                    |> Expect.equal [ "pirate", "moon", "christmas", "jungle", "martian", "subnautical" ]
        , test "stored subnautical choice resolves to Vedenalainen kartta" <|
            \_ ->
                Theme.byName "subnautical"
                    |> Expect.equal Theme.subnautical
        , test "the subnautical record is fully filled with its own folder" <|
            \_ ->
                ( isComplete Theme.subnautical
                , List.all (String.contains "subnautical")
                    [ Theme.subnautical.artDir
                    , Theme.subnautical.coinBack
                    , Theme.subnautical.music.menu
                    , Theme.subnautical.music.mainLoop
                    , Theme.subnautical.music.treasureNear
                    , Theme.subnautical.music.tension
                    , Theme.subnautical.sfx.diceRoll
                    , Theme.subnautical.sfx.coinFlip
                    , Theme.subnautical.sfx.coinGain
                    , Theme.subnautical.sfx.pirates
                    , Theme.subnautical.sfx.balloon
                    , Theme.subnautical.sfx.winFanfare
                    , Theme.subnautical.craftArt
                    , Theme.subnautical.craftFlight
                    , Theme.subnautical.menuCoin
                    , Theme.subnautical.postcards
                    ]
                )
                    |> Expect.equal ( True, True )
        , test "stored martian choice resolves to Marsin kartta" <|
            \_ ->
                Theme.byName "martian"
                    |> Expect.equal Theme.martian
        , test "the martian record is fully filled with its own folder" <|
            \_ ->
                ( isComplete Theme.martian
                , List.all (String.contains "martian")
                    [ Theme.martian.artDir
                    , Theme.martian.coinBack
                    , Theme.martian.music.menu
                    , Theme.martian.music.mainLoop
                    , Theme.martian.music.treasureNear
                    , Theme.martian.music.tension
                    , Theme.martian.sfx.diceRoll
                    , Theme.martian.sfx.coinFlip
                    , Theme.martian.sfx.coinGain
                    , Theme.martian.sfx.pirates
                    , Theme.martian.sfx.balloon
                    , Theme.martian.sfx.winFanfare
                    , Theme.martian.craftArt
                    , Theme.martian.craftFlight
                    , Theme.martian.menuCoin
                    , Theme.martian.postcards
                    ]
                )
                    |> Expect.equal ( True, True )
        , test "stored jungle choice resolves to Viidakkosaari" <|
            \_ ->
                Theme.byName "jungle"
                    |> Expect.equal Theme.jungle
        , test "the jungle record is fully filled with its own folder" <|
            \_ ->
                ( isComplete Theme.jungle
                , List.all (String.contains "jungle")
                    [ Theme.jungle.artDir
                    , Theme.jungle.coinBack
                    , Theme.jungle.music.menu
                    , Theme.jungle.music.mainLoop
                    , Theme.jungle.music.treasureNear
                    , Theme.jungle.music.tension
                    , Theme.jungle.sfx.diceRoll
                    , Theme.jungle.sfx.coinFlip
                    , Theme.jungle.sfx.coinGain
                    , Theme.jungle.sfx.pirates
                    , Theme.jungle.sfx.balloon
                    , Theme.jungle.sfx.winFanfare
                    , Theme.jungle.craftArt
                    , Theme.jungle.craftFlight
                    , Theme.jungle.menuCoin
                    , Theme.jungle.postcards
                    ]
                )
                    |> Expect.equal ( True, True )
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
        , test "every subnautical coin face is a shipped file (see static/sw.js)" <|
            \_ ->
                [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> List.map (Theme.coinFace Theme.subnautical)
                    |> Expect.equal
                        [ Just "../coins/faces/subnautical-treasure.webp"
                        , Just "../coins/faces/subnautical-ruby.webp"
                        , Just "../coins/faces/subnautical-emerald.webp"
                        , Just "../coins/faces/subnautical-topaz.webp"
                        , Just "../coins/faces/subnautical-pirates.webp"
                        , Just "../themes/subnautical/coin-treasuremap.svg"
                        , Just "../coins/faces/subnautical-blank.webp"
                        ]
        , test "every martian coin face is a shipped file (see static/sw.js)" <|
            \_ ->
                [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> List.map (Theme.coinFace Theme.martian)
                    |> Expect.equal
                        [ Just "../coins/faces/martian-treasure.webp"
                        , Just "../coins/faces/martian-ruby.webp"
                        , Just "../coins/faces/martian-emerald.webp"
                        , Just "../coins/faces/martian-topaz.webp"
                        , Just "../coins/faces/martian-pirates.webp"
                        , Just "../themes/martian/coin-treasuremap.svg"
                        , Just "../coins/faces/martian-blank.webp"
                        ]
        , test "every jungle coin face is a shipped file (see static/sw.js)" <|
            \_ ->
                [ Treasure, Ruby, Emerald, Topaz, Pirates, TreasureMap, Blank ]
                    |> List.map (Theme.coinFace Theme.jungle)
                    |> Expect.equal
                        [ Just "../coins/faces/jungle-treasure.webp"
                        , Just "../coins/faces/jungle-ruby.webp"
                        , Just "../coins/faces/jungle-emerald.webp"
                        , Just "../coins/faces/jungle-topaz.webp"
                        , Just "../coins/faces/jungle-pirates.webp"
                        , Just "../themes/jungle/coin-treasuremap.svg"
                        , Just "../coins/faces/jungle-blank.webp"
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
