module Theme exposing (Music, Sfx, Theme, all, byName, coinFace, jyvaskyla, moon, pirate)

{-| A theme's sounds and flying craft. The game asks the active theme for its
sound ids and sends them to `src/audio.js`, which plays
`static/audio/<id>.ogg`; a new theme can ship its own tracks and craft art
without game code changes.
-}

import Map
import Stone exposing (Stone(..))


{-| Music loops for the game moments.
-}
type alias Music =
    { menu : String
    , mainLoop : String
    , treasureNear : String
    , tension : String
    }


{-| One-shot sound effects.
-}
type alias Sfx =
    { diceRoll : String
    , coinFlip : String
    , coinGain : String
    , pirates : String
    , balloon : String
    , winFanfare : String
    }


{-| `craftArt`: the craft bobbing at a port when a flight is possible;
`craftFlight`: the craft that travels an air route; `craftBob`: how far (in
drawing units) the waiting craft bobs up and down. Art files are in
`static/art/`; both are drawn 96x134 with the basket/base centre at (48, 119).

The other fields: `name` (stored choice), `className` (the `.app` root class
its CSS is scoped to), `artDir` (map art folder relative to `art/`; the map
uses the same file names in every folder), `coinBack` (the close-up coin back,
relative to `art/`), whether the theme has the sea decorations and the
"X marks the spot" art, and `coinFaces`: the file prefix of its rendered coin
faces in `static/coins/faces/` (`Nothing`: flat discs), and `mapStyle`:
islands in a sea, or land with lakes. `menuCoin` is the rendered coin on the
theme's chooser button (relative to `art/`). Sound and craft ids are relative to `audio/` and
`art/`, so `../themes/<name>/...` reaches a theme folder.

-}
type alias Theme =
    { name : String
    , className : String
    , artDir : String
    , coinBack : String
    , seaDecorations : Bool
    , xMark : Bool
    , music : Music
    , sfx : Sfx
    , craftArt : String
    , craftFlight : String
    , craftBob : Float
    , coinFaces : Maybe String
    , mapStyle : Map.Style
    , menuCoin : String
    }


{-| The pirate theme (the files in `static/audio/`, the hot-air balloon).
-}
pirate : Theme
pirate =
    { name = "pirate"
    , className = "theme-map"
    , artDir = ""
    , coinBack = "../coins/pirate-back.svg"
    , seaDecorations = True
    , xMark = True
    , music =
        { menu = "music-shanty-chorus"
        , mainLoop = "music-shanty-march"
        , treasureNear = "music-shanty-fanfare"
        , tension = "music-storm"
        }
    , sfx =
        { diceRoll = "sfx-dice-roll"
        , coinFlip = "sfx-coin-flip"
        , coinGain = "sfx-coin-gain"
        , pirates = "sfx-pirates"
        , balloon = "sfx-balloon"
        , winFanfare = "sfx-win-fanfare"
        }
    , craftArt = "balloon.svg"
    , craftFlight = "balloon.svg"
    , craftBob = 8
    , coinFaces = Just "pirate"
    , mapStyle = Map.IslandsInSea
    , menuCoin = "../menu/coin-pirate.webp"
    }


{-| The moon theme (`static/themes/moon/`): crater highlands, a rover and a
lander, a star-balloon, and its own synthesised music and effects.
-}
moon : Theme
moon =
    { name = "moon"
    , className = "theme-moon"
    , artDir = "../themes/moon/"
    , coinBack = "../coins/moon-back.svg"
    , seaDecorations = False
    , xMark = False
    , music =
        { menu = "../themes/moon/audio/music-menu"
        , mainLoop = "../themes/moon/audio/music-main"
        , treasureNear = "../themes/moon/audio/music-treasure"
        , tension = "../themes/moon/audio/music-tension"
        }
    , sfx =
        { diceRoll = "../themes/moon/audio/sfx-dice-roll"
        , coinFlip = "../themes/moon/audio/sfx-coin-flip"
        , coinGain = "../themes/moon/audio/sfx-coin-gain"
        , pirates = "../themes/moon/audio/sfx-comet-take"
        , balloon = "../themes/moon/audio/sfx-lander"
        , winFanfare = "../themes/moon/audio/sfx-win-fanfare"
        }
    , craftArt = "../themes/moon/balloon-star.svg"
    , craftFlight = "../themes/moon/balloon-star.svg"
    , craftBob = 6
    , coinFaces = Just "moon"
    , mapStyle = Map.IslandsInSea
    , menuCoin = "../menu/coin-moon.webp"
    }


{-| The Jyväskylä theme (`static/themes/jyvaskyla/`): lakes and forest
islands, churches and cottages as ports, a hiker and a boat, a loon and a
lake steamer, and its own music and effects.
-}
jyvaskyla : Theme
jyvaskyla =
    { name = "jyvaskyla"
    , className = "theme-jyvaskyla"
    , artDir = "../themes/jyvaskyla/"
    , coinBack = "../themes/jyvaskyla/coin-back.svg"
    , seaDecorations = True
    , xMark = True
    , music =
        { menu = "../themes/jyvaskyla/audio/music-menu"
        , mainLoop = "../themes/jyvaskyla/audio/music-main"
        , treasureNear = "../themes/jyvaskyla/audio/music-treasure"
        , tension = "../themes/jyvaskyla/audio/music-tension"
        }
    , sfx =
        { diceRoll = "../themes/jyvaskyla/audio/sfx-dice-roll"
        , coinFlip = "../themes/jyvaskyla/audio/sfx-coin-flip"
        , coinGain = "../themes/jyvaskyla/audio/sfx-coin-gain"
        , pirates = "../themes/jyvaskyla/audio/sfx-pirates"
        , balloon = "../themes/jyvaskyla/audio/sfx-balloon"
        , winFanfare = "../themes/jyvaskyla/audio/sfx-win-fanfare"
        }
    , craftArt = "../themes/jyvaskyla/balloon.svg"
    , craftFlight = "../themes/jyvaskyla/balloon.svg"
    , craftBob = 7
    , coinFaces = Nothing
    , mapStyle = Map.LandWithLakes
    , menuCoin = "../menu/coin-jyvaskyla.webp"
    }


{-| The close-up face of a turned coin (relative to `art/`), if the theme has
one: the treasure map is the theme's `coin-treasuremap.svg`; the others are
the rendered `coins/faces/<prefix>-<type>.webp`. The moon calls its topaz
"gold".
-}
coinFace : Theme -> Stone -> Maybe String
coinFace theme stone =
    if stone == TreasureMap then
        -- every theme draws its own treasure-map coin (the mini map is added
        -- by the view)
        Just (theme.artDir ++ "coin-treasuremap.svg")

    else
        coinRender theme stone


coinRender : Theme -> Stone -> Maybe String
coinRender theme stone =
    let
        kind =
            case stone of
                Treasure ->
                    "treasure"

                Ruby ->
                    "ruby"

                Emerald ->
                    "emerald"

                Topaz ->
                    if theme.coinFaces == Just "moon" then
                        "gold"

                    else
                        "topaz"

                Pirates ->
                    "pirates"

                TreasureMap ->
                    "horseshoe"

                Blank ->
                    "blank"
    in
    Maybe.map (\prefix -> "../coins/faces/" ++ prefix ++ "-" ++ kind ++ ".webp") theme.coinFaces


{-| Every theme, in the order the chooser shows them.
-}
all : List Theme
all =
    [ pirate, moon, jyvaskyla ]


{-| A theme by its stored name (the pirate theme for anything else).
-}
byName : String -> Theme
byName name =
    all |> List.filter (\t -> t.name == name) |> List.head |> Maybe.withDefault pirate
