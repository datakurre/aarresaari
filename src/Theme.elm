module Theme exposing (Music, Sfx, Theme, albumPicture, all, byName, christmas, coinFace, jungle, martian, moon, pirate, postcardFor, postcardVariants, subnautical)

{-| A theme's sounds and flying craft. The game asks the active theme for its
sound ids and sends them to `src/audio.js`, which plays
`static/audio/<id>.ogg`; a new theme can ship its own tracks and craft art
without game code changes.
-}

import Postcard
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
faces in `static/coins/faces/` (`Nothing`: flat discs). `menuCoin` is the
rendered coin on the theme's chooser button (relative to `art/`).
`postcards` is the folder of its event postcards, relative to the site root
(`static/`), unlike the art paths: see `postcardFor`. Sound and
craft ids are relative to `audio/` and `art/`, so `../themes/<name>/...`
reaches a theme folder.

-}
type alias Theme =
    { name : String
    , className : String
    , artDir : String
    , coinBack : String
    , seaDecorations : Bool
    , music : Music
    , sfx : Sfx
    , craftArt : String
    , craftFlight : String
    , craftBob : Float
    , coinFaces : Maybe String
    , menuCoin : String
    , postcards : String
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
    , menuCoin = "../menu/coin-pirate.webp"
    , postcards = "postcards/pirate/"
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
    , menuCoin = "../menu/coin-moon.webp"
    , postcards = "postcards/moon/"
    }


{-| The Joulusaari winter theme: snowy islands, warm cabins, an explorer,
and original seasonal music and effects in `static/themes/christmas/`.
-}
christmas : Theme
christmas =
    { name = "christmas"
    , className = "theme-christmas"
    , artDir = "../themes/christmas/"
    , coinBack = "../themes/christmas/coin-back.svg"
    , seaDecorations = False
    , music =
        { menu = "../themes/christmas/audio/music-menu"
        , mainLoop = "../themes/christmas/audio/music-main"
        , treasureNear = "../themes/christmas/audio/music-treasure"
        , tension = "../themes/christmas/audio/music-tension"
        }
    , sfx =
        { diceRoll = "../themes/christmas/audio/sfx-dice-roll"
        , coinFlip = "../themes/christmas/audio/sfx-coin-flip"
        , coinGain = "../themes/christmas/audio/sfx-coin-gain"
        , pirates = "../themes/christmas/audio/sfx-snowstorm"
        , balloon = "../themes/christmas/audio/sfx-balloon"
        , winFanfare = "../themes/christmas/audio/sfx-win-fanfare"
        }
    , craftArt = "../themes/christmas/balloon.svg"
    , craftFlight = "../themes/christmas/balloon.svg"
    , craftBob = 7
    , coinFaces = Just "christmas"
    , menuCoin = "../menu/coin-christmas.webp"
    , postcards = "postcards/christmas/"
    }


{-| The Viidakkosaari jungle theme (`static/themes/jungle/`): river-teal
water, rainforest islands with ruins and stilt huts, an explorer in a blue
shirt, a dugout sailboat, a leaf-marked balloon, and original marimba and
hand-drum music with monkey and bird effects.
-}
jungle : Theme
jungle =
    { name = "jungle"
    , className = "theme-jungle"
    , artDir = "../themes/jungle/"
    , coinBack = "../themes/jungle/coin-back.svg"
    , seaDecorations = False
    , music =
        { menu = "../themes/jungle/audio/music-menu"
        , mainLoop = "../themes/jungle/audio/music-main"
        , treasureNear = "../themes/jungle/audio/music-treasure"
        , tension = "../themes/jungle/audio/music-tension"
        }
    , sfx =
        { diceRoll = "../themes/jungle/audio/sfx-dice-roll"
        , coinFlip = "../themes/jungle/audio/sfx-coin-flip"
        , coinGain = "../themes/jungle/audio/sfx-coin-gain"
        , pirates = "../themes/jungle/audio/sfx-monkeys"
        , balloon = "../themes/jungle/audio/sfx-balloon"
        , winFanfare = "../themes/jungle/audio/sfx-win-fanfare"
        }
    , craftArt = "../themes/jungle/balloon.svg"
    , craftFlight = "../themes/jungle/balloon.svg"
    , craftBob = 7
    , coinFaces = Just "jungle"
    , menuCoin = "../menu/coin-jungle.webp"
    , postcards = "postcards/jungle/"
    }


{-| The Marsin kartta martian theme (`static/themes/martian/`): a rust-red
sea of dust, ochre mesas and craters, domed outposts, blue-green canals, a
rover with an explorer in a rust suit, a dust-sand skiff, an ochre survey
balloon, and original pulse-lead and copper-bell music with a dust-storm
effect.
-}
martian : Theme
martian =
    { name = "martian"
    , className = "theme-martian"
    , artDir = "../themes/martian/"
    , coinBack = "../themes/martian/coin-back.svg"
    , seaDecorations = False
    , music =
        { menu = "../themes/martian/audio/music-menu"
        , mainLoop = "../themes/martian/audio/music-main"
        , treasureNear = "../themes/martian/audio/music-treasure"
        , tension = "../themes/martian/audio/music-tension"
        }
    , sfx =
        { diceRoll = "../themes/martian/audio/sfx-dice-roll"
        , coinFlip = "../themes/martian/audio/sfx-coin-flip"
        , coinGain = "../themes/martian/audio/sfx-coin-gain"
        , pirates = "../themes/martian/audio/sfx-dust-storm"
        , balloon = "../themes/martian/audio/sfx-balloon"
        , winFanfare = "../themes/martian/audio/sfx-win-fanfare"
        }
    , craftArt = "../themes/martian/balloon.svg"
    , craftFlight = "../themes/martian/balloon.svg"
    , craftBob = 6
    , coinFaces = Just "martian"
    , menuCoin = "../menu/coin-martian.webp"
    , postcards = "postcards/martian/"
    }


{-| The Vedenalainen kartta subnautical theme (`static/themes/subnautical/`):
an abyssal-teal seabed with coral reefs, a sunken brass habitat and stone
ruins as ports, kelp-green currents, a brass-helmeted diver, a small brass
submersible, a glass bubble craft for flights, and original deep-flute and
diving-bell music with an undertow effect.
-}
subnautical : Theme
subnautical =
    { name = "subnautical"
    , className = "theme-subnautical"
    , artDir = "../themes/subnautical/"
    , coinBack = "../themes/subnautical/coin-back.svg"
    , seaDecorations = False
    , music =
        { menu = "../themes/subnautical/audio/music-menu"
        , mainLoop = "../themes/subnautical/audio/music-main"
        , treasureNear = "../themes/subnautical/audio/music-treasure"
        , tension = "../themes/subnautical/audio/music-tension"
        }
    , sfx =
        { diceRoll = "../themes/subnautical/audio/sfx-dice-roll"
        , coinFlip = "../themes/subnautical/audio/sfx-coin-flip"
        , coinGain = "../themes/subnautical/audio/sfx-coin-gain"
        , pirates = "../themes/subnautical/audio/sfx-undertow"
        , balloon = "../themes/subnautical/audio/sfx-balloon"
        , winFanfare = "../themes/subnautical/audio/sfx-win-fanfare"
        }
    , craftArt = "../themes/subnautical/balloon.svg"
    , craftFlight = "../themes/subnautical/balloon.svg"
    , craftBob = 6
    , coinFaces = Just "subnautical"
    , menuCoin = "../menu/coin-subnautical.webp"
    , postcards = "postcards/subnautical/"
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


{-| The primary landscape picture of an event's postcard in the theme, if it
ships: `postcards/<theme>/<slug>-landscape.webp` (relative to the site root),
when that path is in `shipped` (the landscape cards the build found, see
`vite.config.js`). `Nothing` means the event has no card in this theme yet and
the game shows none (never a portrait picture in the landscape card).
-}
postcardFor : List String -> Theme -> Postcard.Event -> Maybe String
postcardFor shipped theme event =
    List.head (postcardVariants shipped theme event)


{-| Every shipped picture of an event's postcard in the theme, the primary
first, then its alternatives `postcards/<theme>/<slug>-landscape-alt-<n>.webp`
in order of `n` (only those in `shipped`). Empty when the primary does not
ship: an alternative never stands in for a missing primary. The game picks
one at random (`Postcard.pickVariant`).
-}
postcardVariants : List String -> Theme -> Postcard.Event -> List String
postcardVariants shipped theme event =
    let
        base =
            theme.postcards ++ Postcard.slug event ++ "-landscape"

        primary =
            base ++ ".webp"

        altNumber path =
            if String.startsWith (base ++ "-alt-") path && String.endsWith ".webp" path then
                path
                    |> String.dropLeft (String.length base + 5)
                    |> String.dropRight 5
                    |> (\n ->
                            if String.all Char.isDigit n then
                                String.toInt n

                            else
                                Nothing
                       )
                    |> Maybe.map (\n -> ( n, path ))

            else
                Nothing
    in
    if List.member primary shipped then
        primary :: (List.filterMap altNumber shipped |> List.sortBy Tuple.first |> List.map Tuple.second)

    else
        []


{-| The picture of an event's stamp and its album card in the theme: the
primary landscape card, or, if only alternatives ship, the first of them
(lowest `n`). `Nothing` if the theme has no picture for the event.
-}
albumPicture : List String -> Theme -> Postcard.Event -> Maybe String
albumPicture shipped theme event =
    let
        base =
            theme.postcards ++ Postcard.slug event ++ "-landscape"

        primary =
            base ++ ".webp"

        withPrimary =
            primary :: List.filter (\p -> String.startsWith (base ++ "-alt-") p) shipped
    in
    if List.member primary shipped then
        Just primary

    else
        -- (`postcardVariants` with the primary listed: its alternatives in order)
        postcardVariants withPrimary theme event |> List.drop 1 |> List.head


{-| Every theme, in the order the chooser shows them.
-}
all : List Theme
all =
    [ pirate, moon, christmas, jungle, martian, subnautical ]


{-| A theme by its stored name (the pirate theme for anything else).
-}
byName : String -> Theme
byName name =
    all |> List.filter (\t -> t.name == name) |> List.head |> Maybe.withDefault pirate
