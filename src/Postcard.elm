module Postcard exposing
    ( Event(..), all, slug, label, name
    , forMove
    , aspect
    , Card, Deck, newDeck, pickVariant, add, reveal, loaded, failed, dismiss
    , fromSlug, close, stamp, stepAlbum, encodeAlbum, decodeAlbum
    )

{-| Event postcards: a full-screen picture card shown when something
memorable happens (a gem, the pirates, a trap, the first voyage...). The
pictures are text-free; the Finnish `label` is only an aria-label.

`forMove` reads which events a move produced from the game states before and
after it: the turned coin and its `Stone` effect, the place where the move
ended, the trap, bounty and turn fields, and the Finnish log messages the move
added. It adds no game state.

A `Deck` is the presentation state: each card is shown at most once a game,
cards from one move queue behind each other in story order, a card opens
only once its picture has loaded, and one tap closes a card (the next queued
one then shows).

The cards are landscape pictures (`aspect`); which ones ship is decided per
theme by `Theme.postcardVariants`. An event can have several pictures (the
primary card and its `-landscape-alt-<n>` alternatives, forming one series
per variant): `add` picks from the deck's fixed seed (`pickVariant`), so
every card on the same map uses the same series reproducibly. The picked
picture is the card's for good. If it fails to load, the card falls back to
the primary picture once; if that fails too (or the primary was the pick),
it is skipped.

@docs Event, all, slug, label, name
@docs forMove
@docs aspect
@docs Card, Deck, newDeck, pickVariant, add, reveal, loaded, failed, dismiss

The stamp album: closing a card that was shown (its picture loaded) earns
its event's stamp (`close`), once per event, in the order earned. The album
is kept across games, per theme, as a JSON list of slugs (`encodeAlbum`,
`decodeAlbum`). Stamps are cosmetic: they change nothing in the game.

@docs fromSlug, close, stamp, stepAlbum, encodeAlbum, decodeAlbum

-}

import Dict
import Game
import Json.Decode as D
import Json.Encode as E
import Map exposing (Kind(..), SpecialPlace(..))
import Random
import Stone exposing (Stone(..))


{-| Every event with a postcard (one picture per event and theme).
-}
type Event
    = IslandLandfall
    | FirstSeaVoyage
    | FirstBalloonFlight
    | FreeSail
    | PiratesCoveDiscovery
    | PortRoyalBounty
    | TopazHaul
    | EmeraldHaul
    | RubyHaul
    | CartagenaDoubleHaul
    | TreasureMapClue
    | TreasureFound
    | PiratesStealPurse
    | Marooned
    | MangroveTrapped
    | HurricaneStrike
    | EscapedTrap
    | TreasureReturned
    | Mutiny


{-| Every event, in the order of `tools/art/postcards/README.md`.
-}
all : List Event
all =
    [ IslandLandfall
    , FirstSeaVoyage
    , FirstBalloonFlight
    , FreeSail
    , PiratesCoveDiscovery
    , PortRoyalBounty
    , TopazHaul
    , EmeraldHaul
    , RubyHaul
    , CartagenaDoubleHaul
    , TreasureMapClue
    , TreasureFound
    , PiratesStealPurse
    , Marooned
    , MangroveTrapped
    , HurricaneStrike
    , EscapedTrap
    , TreasureReturned
    , Mutiny
    ]


{-| The picture's file name (without `.webp`) in each theme's postcard
folder, `static/postcards/<theme>/`.
-}
slug : Event -> String
slug event =
    case event of
        IslandLandfall ->
            "island-landfall"

        FirstSeaVoyage ->
            "first-sea-voyage"

        FirstBalloonFlight ->
            "first-balloon-flight"

        FreeSail ->
            "free-sail"

        PiratesCoveDiscovery ->
            "pirates-cove-discovery"

        PortRoyalBounty ->
            "port-royal-bounty"

        TopazHaul ->
            "topaz-haul"

        EmeraldHaul ->
            "emerald-haul"

        RubyHaul ->
            "ruby-haul"

        CartagenaDoubleHaul ->
            "cartagena-double-haul"

        TreasureMapClue ->
            "treasure-map-clue"

        TreasureFound ->
            "treasure-found"

        PiratesStealPurse ->
            "pirates-steal-purse"

        Marooned ->
            "marooned"

        MangroveTrapped ->
            "mangrove-trapped"

        HurricaneStrike ->
            "hurricane-strike"

        EscapedTrap ->
            "escaped-trap"

        TreasureReturned ->
            "treasure-returned"

        Mutiny ->
            "mutiny"


{-| The card's Finnish description (aria-label only, never on screen).
-}
label : Event -> String
label event =
    "Postikortti: " ++ name event


{-| The event in a few Finnish words (aria-labels only: the card's `label`,
and the stamp's "Postimerkki: ..." in the album).
-}
name : Event -> String
name event =
    case event of
        IslandLandfall ->
            "uusi saari näkyvissä"

        FirstSeaVoyage ->
            "ensimmäinen merimatka"

        FirstBalloonFlight ->
            "ensimmäinen ilmapallolento"

        FreeSail ->
            "kalastajat ottavat sinut kyytiin"

        PiratesCoveDiscovery ->
            "löysit Merirosvojen poukaman"

        PortRoyalBounty ->
            "kuvernööri maksoi kaapparipalkkion"

        TopazHaul ->
            "löysit topaasin"

        EmeraldHaul ->
            "löysit smaragdin"

        RubyHaul ->
            "löysit rubiinin"

        CartagenaDoubleHaul ->
            "Cartagenassa jalokivi on kaksinkertaisen arvoinen"

        TreasureMapClue ->
            "löysit aarrekartan"

        TreasureFound ->
            "löysit Aarressaaren aarteen"

        PiratesStealPurse ->
            "merirosvot veivät kukkarosi"

        Marooned ->
            "jäit autiosaarelle"

        MangroveTrapped ->
            "jouduit mangrovesuohon"

        HurricaneStrike ->
            "hurrikaani iskee"

        EscapedTrap ->
            "pääsit vapaaksi"

        TreasureReturned ->
            "toit aarteen turvaan"

        Mutiny ->
            "miehistö kyllästyi etsintään"



-- EVENTS OF A MOVE


{-| The events one move produced, from the game before and after it, in story
order: the journey (sea fee, balloon, free sail), the arrival (a new island,
the cove), the coin turned there, the place's own effect (bounty, traps),
an escape, and the end of the game.

  - `FirstSeaVoyage`: the move paid the sea fee ("Maksoit laivamatkasta").
  - `FirstBalloonFlight`: a balloon flight ("Lensit ilmapallolla").
  - `FreeSail`: the fishers' free sail ("Kukkarosi on tyhjä, mutta kalastajat").
  - `IslandLandfall`: the move ended at a port (not a start or the marooning
    islet, which have their own cards) on another island than Tortuga's.
  - `PiratesCoveDiscovery`: the move ended at Merirosvojen poukama, without
    winning there.
  - Coins: the stone turned at the end of the move. A gem at Cartagena is
    `CartagenaDoubleHaul`; a blank at the hurricane coast (turns lost) is
    `HurricaneStrike`; a plain blank has no card.
  - `PortRoyalBounty`, `Marooned`, `MangroveTrapped`: the bounty was paid or
    the trap began.
  - `EscapedTrap`: a trap ended without moving (a roll of 1 or 2; flying off
    the islet is the balloon's card).
  - `TreasureReturned` / `Mutiny`: the game was won / lost.

The "first" cards are first because a `Deck` shows each card once a game.

-}
forMove : Game.Model -> Game.Model -> List Event
forMove before after =
    let
        added =
            List.take (List.length after.log - List.length before.log) after.log

        logged prefix =
            List.any (String.startsWith prefix) added

        turned =
            if List.length after.collected > List.length before.collected then
                List.head after.collected |> Maybe.andThen (\id -> Dict.get id after.turned)

            else
                Nothing

        node id =
            Map.getNode id after.map

        endKind =
            node after.position |> Maybe.map .kind

        moved =
            after.position /= before.position

        won =
            Game.isWon after && not (Game.isWon before)

        newIsland =
            case endKind of
                Just kind ->
                    Map.isStop kind
                        && (kind /= Start)
                        && (kind /= Island)
                        && (Maybe.andThen .landmass (node after.position) /= Maybe.andThen .landmass (node Map.homeId))

                Nothing ->
                    False

        coin =
            case turned of
                Just Treasure ->
                    [ TreasureFound ]

                Just Pirates ->
                    [ PiratesStealPurse ]

                Just TreasureMap ->
                    [ TreasureMapClue ]

                Just Blank ->
                    when (before.skipTurns == 0 && after.skipTurns > 0) HurricaneStrike

                Just gem ->
                    if endKind == Just (Special TreasurePort) then
                        [ CartagenaDoubleHaul ]

                    else
                        case gem of
                            Ruby ->
                                [ RubyHaul ]

                            Emerald ->
                                [ EmeraldHaul ]

                            _ ->
                                [ TopazHaul ]

                Nothing ->
                    []

        when cond event =
            if cond then
                [ event ]

            else
                []
    in
    List.concat
        [ when (logged "Maksoit laivamatkasta") FirstSeaVoyage
        , when (logged "Lensit ilmapallolla") FirstBalloonFlight
        , when (logged "Kukkarosi on tyhjä, mutta kalastajat") FreeSail
        , when (moved && newIsland) IslandLandfall
        , when (moved && endKind == Just Start && after.position /= Map.homeId && not won) PiratesCoveDiscovery
        , coin
        , when (after.bountyClaimed && not before.bountyClaimed) PortRoyalBounty
        , when (after.trap == Just Game.Marooned && before.trap /= Just Game.Marooned) Marooned
        , when (after.trap == Just Game.InSwamp && before.trap /= Just Game.InSwamp) MangroveTrapped
        , when (before.trap /= Nothing && after.trap == Nothing && not moved) EscapedTrap
        , when won TreasureReturned
        , when (Game.isLost after && not (Game.isLost before)) Mutiny
        ]



-- PRESENTATION STATE


{-| The card's shape, width to height: the landscape pictures are 3:2
(612x408 shipped). The view sizes the card from this one place.
-}
aspect : ( Int, Int )
aspect =
    ( 3, 2 )


{-| A queued card: its `event`, the `image` picked for it (a path relative to
the site root, used for loading and showing), and the event's `primary`
picture (the one fallback if the pick fails to load).
-}
type alias Card =
    { event : Event
    , image : String
    , primary : String
    }


{-| The cards of one game: `seen` every event queued so far (each shows once
a game), `queue` the cards waiting, oldest first, `showing` the card being
opened, `ready` whether its picture has loaded (only then is it visible), and
`seed` the fixed seed used so every card on the map picks the same series.
-}
type alias Deck =
    { seen : List Event
    , queue : List Card
    , showing : Maybe Card
    , ready : Bool
    , seed : Random.Seed
    }


{-| A new game's deck: nothing seen, nothing waiting; the picture picks start
from `seed` (the game's map seed, so one game always picks the same way).
-}
newDeck : Int -> Deck
newDeck seed =
    { seen = [], queue = [], showing = Nothing, ready = False, seed = Random.initialSeed seed }


{-| Pick one of an event's pictures, each with the same chance, and the seed
for the next pick (the seed always advances). `Nothing` for no pictures.
-}
pickVariant : Random.Seed -> List String -> Maybe ( String, Random.Seed )
pickVariant seed candidates =
    case candidates of
        first :: rest ->
            Just (Random.step (Random.uniform first rest) seed)

        [] ->
            Nothing


{-| Queue the cards of a move that this game has not seen yet (they show on
`reveal`); a card seen before is skipped. `variants` gives an event's
pictures, primary first (`Theme.postcardVariants`); an event with none gets
no card. Each queued card's picture is picked from the deck's fixed seed
(`pickVariant`), keeping the same series across the whole map.
-}
add : (Event -> List String) -> List Event -> Deck -> Deck
add variants events deck =
    List.foldl
        (\event d ->
            if List.member event d.seen then
                d

            else
                case ( variants event, pickVariant d.seed (variants event) ) of
                    ( primary :: _, Just ( image, _ ) ) ->
                        { d
                            | seen = d.seen ++ [ event ]
                            , queue = d.queue ++ [ { event = event, image = image, primary = primary } ]
                        }

                    _ ->
                        d
        )
        deck
        events


{-| Start opening the next waiting card (it shows once `loaded`), unless one
is already open.
-}
reveal : Deck -> Deck
reveal deck =
    case ( deck.showing, deck.queue ) of
        ( Nothing, next :: rest ) ->
            { deck | showing = Just next, queue = rest, ready = False }

        _ ->
            deck


{-| The open card's picture has loaded: show it.
-}
loaded : Deck -> Deck
loaded deck =
    { deck | ready = deck.showing /= Nothing }


{-| The open card's picture failed to load (offline and never shown before,
say): an alternative falls back to the event's primary picture once; the
primary itself failing skips the card (`dismiss`).
-}
failed : Deck -> Deck
failed deck =
    case deck.showing of
        Just card ->
            if card.image /= card.primary then
                { deck | showing = Just { card | image = card.primary }, ready = False }

            else
                dismiss deck

        Nothing ->
            deck


{-| Close the open card; the next waiting one (if any) starts opening
straight away.
-}
dismiss : Deck -> Deck
dismiss deck =
    reveal { deck | showing = Nothing, ready = False }



-- STAMP ALBUM


{-| The event with this slug (`slug`), if any.
-}
fromSlug : String -> Maybe Event
fromSlug wanted =
    List.filter (\e -> slug e == wanted) all |> List.head


{-| Close the open card (`dismiss`); a card that was shown (its picture had
loaded) adds its event's stamp to `album` (`stamp`). A card closed or skipped
before it showed earns nothing.
-}
close : List Event -> Deck -> ( Deck, List Event )
close album deck =
    ( dismiss deck
    , case ( deck.showing, deck.ready ) of
        ( Just card, True ) ->
            stamp card.event album

        _ ->
            album
    )


{-| Add an event's stamp at the end of the album, unless it is there already
(each event gives one stamp).
-}
stamp : Event -> List Event -> List Event
stamp event album =
    if List.member event album then
        album

    else
        album ++ [ event ]


{-| The stamp `by` places after `event` in the album (negative: before),
wrapping round at either end. `Nothing` if `event` is not in the album.
-}
stepAlbum : Int -> List Event -> Event -> Maybe Event
stepAlbum by album event =
    let
        n =
            List.length album

        index =
            List.indexedMap Tuple.pair album
                |> List.filter (\( _, e ) -> e == event)
                |> List.head
                |> Maybe.map Tuple.first
    in
    index
        |> Maybe.andThen (\i -> List.drop (modBy n (i + by)) album |> List.head)


{-| The album as stored: a JSON array of event slugs, in album order.
-}
encodeAlbum : List Event -> String
encodeAlbum album =
    E.encode 0 (E.list (slug >> E.string) album)


{-| A stored album: `Nothing` unless it is a JSON array of strings (corrupt
data is ignored); unknown slugs and repeats are dropped.
-}
decodeAlbum : String -> Maybe (List Event)
decodeAlbum json =
    D.decodeString (D.list D.string) json
        |> Result.toMaybe
        |> Maybe.map (List.filterMap fromSlug >> List.foldl stamp [])
