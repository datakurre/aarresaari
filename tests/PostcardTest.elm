module PostcardTest exposing (suite)

import Dict
import Expect
import Game exposing (Move(..), Phase(..))
import Map exposing (Kind(..), SpecialPlace(..), Transport(..))
import Postcard exposing (Event(..))
import Random
import Stone exposing (Stone(..))
import Test exposing (Test, describe, test)
import Theme


{-| Ids fixed by Map's renumbering.
-}
coveId : Int
coveId =
    1


portRoyalId : Int
portRoyalId =
    2


isletId : Int
isletId =
    3


treasurePortId : Int
treasurePortId =
    4


hurricaneId : Int
hurricaneId =
    5


plainPortId : Int
plainPortId =
    6


expectedSlugs : List String
expectedSlugs =
    [ "island-landfall", "first-sea-voyage", "first-balloon-flight", "free-sail", "pirates-cove-discovery", "port-royal-bounty", "topaz-haul", "emerald-haul", "ruby-haul", "cartagena-double-haul", "treasure-map-clue", "treasure-found", "pirates-steal-purse", "marooned", "mangrove-trapped", "hurricane-strike", "escaped-trap", "treasure-returned", "mutiny" ]


{-| A game standing at `id` with no coins left on the board.
-}
bare : Int -> Game.Model
bare seed =
    let
        g =
            Game.init seed
    in
    { g | stones = Dict.empty }


withStone : Int -> Stone -> Game.Model -> Game.Model
withStone id stone model =
    { model | position = id, stones = Dict.singleton id stone }


walking : Int -> Game.Model -> Game.Model
walking steps model =
    { model | phase = Walking { roll = Just steps, remaining = steps, transport = Nothing, path = [ model.position ] } }


{-| The events of a move.
-}
eventsOf : Move -> Game.Model -> List Event
eventsOf move before =
    Postcard.forMove before (Game.applyMove move before)


{-| The events of a coin turned where the game stands.
-}
coinEvents : Int -> Stone -> List Event
coinEvents id stone =
    let
        before =
            withStone id stone (Game.init 2)
    in
    Postcard.forMove before (Game.revealStone before)


{-| The events of a one-step walk into `id` from a neighbour, over a range of
seeds (the first game where `id` has a neighbour the walk can come from).
-}
stepInto : (Game.Model -> Maybe Int) -> (Game.Model -> Game.Model) -> Maybe (List Event)
stepInto target setup =
    List.range 1 40
        |> List.filterMap
            (\seed ->
                let
                    g =
                        setup (bare seed)
                in
                target g
                    |> Maybe.andThen
                        (\id ->
                            (Map.neighbours Land id g.map ++ Map.neighbours Sea id g.map)
                                |> List.filterMap
                                    (\from ->
                                        let
                                            before =
                                                walking 1 { g | position = from }
                                        in
                                        if List.member id (Game.destinations before) then
                                            Just (eventsOf (WalkTo id) before)

                                        else
                                            Nothing
                                    )
                                |> List.head
                        )
            )
        |> List.head


nodeWhere : (Game.Model -> Map.Node -> Bool) -> Game.Model -> Maybe Int
nodeWhere predicate g =
    Map.nodeList g.map |> List.filter (predicate g) |> List.head |> Maybe.map .id


homeLandmass : Game.Model -> Maybe Int
homeLandmass g =
    Map.getNode Map.homeId g.map |> Maybe.andThen .landmass


{-| A deck where every event has just its primary picture.
-}
primaryOnly : Event -> List String
primaryOnly e =
    [ Postcard.slug e ++ ".webp" ]


{-| The shipped files of one test build: moon's ruby with two alternatives,
moon's topaz with none, an alternative without its primary (emerald), and
look-alike names that are not alternatives.
-}
testShipped : List String
testShipped =
    [ "postcards/moon/ruby-haul-landscape-alt-2.webp"
    , "postcards/moon/ruby-haul-landscape.webp"
    , "postcards/moon/ruby-haul-landscape-alt-1.webp"
    , "postcards/moon/topaz-haul-landscape.webp"
    , "postcards/moon/emerald-haul-landscape-alt-1.webp"
    , "postcards/moon/ruby-haul-landscape-alt-x.webp"
    , "postcards/moon/ruby-haul-landscape-alt-.webp"
    , "postcards/moon/ruby-haul-landscape-alt-1.png"
    , "postcards/pirate/ruby-haul-landscape-alt-3.webp"
    ]


{-| Picks over seeds 1..n.
-}
picks : Int -> List String -> List (Maybe String)
picks n candidates =
    List.range 1 n |> List.map (\s -> Postcard.pickVariant (Random.initialSeed s) candidates |> Maybe.map Tuple.first)


suite : Test
suite =
    describe "Postcard"
        [ describe "events and files"
            [ test "every event has its own slug, the 19 of the art record" <|
                \_ -> List.map Postcard.slug Postcard.all |> Expect.equal expectedSlugs
            , test "every event has a Finnish aria-label" <|
                \_ ->
                    Postcard.all
                        |> List.all (\e -> String.startsWith "Postikortti: " (Postcard.label e) && String.length (Postcard.label e) > 14)
                        |> Expect.equal True
            , test "the card is landscape" <|
                \_ ->
                    let
                        ( w, h ) =
                            Postcard.aspect
                    in
                    w > h |> Expect.equal True
            , test "a shipped landscape card is found for every theme and event" <|
                \_ ->
                    let
                        path t e =
                            "postcards/" ++ t.name ++ "/" ++ Postcard.slug e ++ "-landscape.webp"

                        shipped =
                            List.concatMap (\t -> List.map (path t) Postcard.all) Theme.all
                    in
                    List.concatMap (\t -> List.map (\e -> Theme.postcardFor shipped t e == Just (path t e)) Postcard.all) Theme.all
                        |> List.all identity
                        |> Expect.equal True
            , test "no landscape file: no card (never the portrait picture)" <|
                \_ ->
                    let
                        portraits =
                            List.concatMap (\t -> List.map (\e -> "postcards/" ++ t.name ++ "/" ++ Postcard.slug e ++ ".webp") Postcard.all) Theme.all
                    in
                    ( List.concatMap (\t -> List.map (Theme.postcardFor [] t) Postcard.all) Theme.all |> List.all ((==) Nothing)
                    , List.concatMap (\t -> List.map (Theme.postcardFor portraits t) Postcard.all) Theme.all |> List.all ((==) Nothing)
                    )
                        |> Expect.equal ( True, True )
            , test "a card ships per theme: the pirate ruby is not the moon ruby" <|
                \_ ->
                    ( Theme.postcardFor [ "postcards/pirate/ruby-haul-landscape.webp" ] Theme.pirate RubyHaul
                    , Theme.postcardFor [ "postcards/pirate/ruby-haul-landscape.webp" ] Theme.moon RubyHaul
                    )
                        |> Expect.equal ( Just "postcards/pirate/ruby-haul-landscape.webp", Nothing )
            ]
        , describe "variants"
            [ test "an event's variants: the primary first, then its shipped alternatives in order" <|
                \_ ->
                    Theme.postcardVariants testShipped Theme.moon RubyHaul
                        |> Expect.equal
                            [ "postcards/moon/ruby-haul-landscape.webp"
                            , "postcards/moon/ruby-haul-landscape-alt-1.webp"
                            , "postcards/moon/ruby-haul-landscape-alt-2.webp"
                            ]
            , test "no alternatives: only the primary; no primary: nothing (an alternative never stands in)" <|
                \_ ->
                    ( Theme.postcardVariants testShipped Theme.moon TopazHaul
                    , Theme.postcardVariants testShipped Theme.moon EmeraldHaul
                    , Theme.postcardVariants testShipped Theme.pirate RubyHaul
                    )
                        |> Expect.equal ( [ "postcards/moon/topaz-haul-landscape.webp" ], [], [] )
            , test "postcardFor is the first variant (the primary)" <|
                \_ ->
                    Postcard.all
                        |> List.all (\e -> Theme.postcardFor testShipped Theme.moon e == List.head (Theme.postcardVariants testShipped Theme.moon e))
                        |> Expect.equal True
            , test "pickVariant: every candidate comes up over a sample of seeds" <|
                \_ ->
                    let
                        candidates =
                            [ "a", "b", "c" ]

                        sample =
                            picks 60 candidates
                    in
                    List.all (\c -> List.member (Just c) sample) candidates
                        |> Expect.equal True
            , test "pickVariant: one candidate is always that one; none is Nothing" <|
                \_ ->
                    ( picks 20 [ "only" ] |> List.all ((==) (Just "only"))
                    , Postcard.pickVariant (Random.initialSeed 7) []
                    )
                        |> Expect.equal ( True, Nothing )
            , test "pickVariant: the same seed gives the same pick" <|
                \_ ->
                    picks 30 [ "a", "b", "c", "d" ]
                        |> Expect.equal (picks 30 [ "a", "b", "c", "d" ])
            , test "pickVariant advances the seed" <|
                \_ ->
                    Postcard.pickVariant (Random.initialSeed 3) [ "a", "b" ]
                        |> Maybe.map Tuple.second
                        |> Expect.notEqual (Just (Random.initialSeed 3))
            , test "add picks each card's picture once, from the deck's seed, reproducibly" <|
                \_ ->
                    let
                        variants e =
                            Theme.postcardVariants testShipped Theme.moon e

                        deckOf seed =
                            Postcard.newDeck seed |> Postcard.add variants [ RubyHaul, TopazHaul, EmeraldHaul ]

                        images seed =
                            List.map .image (deckOf seed).queue
                    in
                    ( ( List.map .event (deckOf 5).queue, images 5 == images 5 )
                    , List.map .primary (deckOf 5).queue
                    , List.range 1 40 |> List.filterMap (images >> List.head)
                        |> List.foldl
                            (\i acc ->
                                if List.member i acc then
                                    acc

                                else
                                    acc ++ [ i ]
                            )
                            []
                        |> List.sort
                    )
                        |> Expect.equal
                            ( ( [ RubyHaul, TopazHaul ], True )
                            , [ "postcards/moon/ruby-haul-landscape.webp", "postcards/moon/topaz-haul-landscape.webp" ]
                            , variants RubyHaul |> List.sort
                            )
            , test "add uses the same series across all cards on one map" <|
                \_ ->
                    let
                        seriesFor e =
                            let
                                s =
                                    Postcard.slug e
                            in
                            [ s ++ "-landscape.webp", s ++ "-landscape-alt-1.webp", s ++ "-landscape-alt-2.webp" ]

                        suffixOf path =
                            if String.endsWith "-alt-1.webp" path then
                                "alt-1"

                            else if String.endsWith "-alt-2.webp" path then
                                "alt-2"

                            else
                                "primary"

                        mapSuffixes seed =
                            Postcard.newDeck seed
                                |> Postcard.add seriesFor [ FirstSeaVoyage, IslandLandfall ]
                                |> Postcard.add seriesFor [ RubyHaul, TreasureFound ]
                                |> .queue
                                |> List.map (.image >> suffixOf)

                        allSame list =
                            case list of
                                first :: rest ->
                                    List.all ((==) first) rest

                                [] ->
                                    False

                        seenSuffixes =
                            List.range 1 30
                                |> List.filterMap (mapSuffixes >> List.head)
                                |> List.foldl
                                    (\s acc ->
                                        if List.member s acc then
                                            acc

                                        else
                                            acc ++ [ s ]
                                    )
                                    []
                                |> List.sort
                    in
                    ( List.range 1 30 |> List.all (mapSuffixes >> allSame)
                    , seenSuffixes
                    )
                        |> Expect.equal ( True, [ "alt-1", "alt-2", "primary" ] )
            , test "a failed alternative falls back to the primary once, then the card is skipped" <|
                \_ ->
                    let
                        alt =
                            { event = RubyHaul, image = "ruby-alt-1.webp", primary = "ruby.webp" }

                        deck =
                            Postcard.newDeck 1
                                |> (\d -> { d | queue = [ alt, { event = Marooned, image = "marooned.webp", primary = "marooned.webp" } ] })
                                |> Postcard.reveal
                                |> Postcard.failed
                    in
                    ( Maybe.map .image deck.showing, Maybe.map .event (Postcard.failed deck).showing )
                        |> Expect.equal ( Just "ruby.webp", Just Marooned )
            , test "the shipped files of every theme give one primary per event, alternatives after it" <|
                \_ ->
                    let
                        base t e =
                            "postcards/" ++ t.name ++ "/" ++ Postcard.slug e ++ "-landscape"

                        shipped =
                            List.concatMap (\t -> List.concatMap (\e -> [ base t e ++ ".webp", base t e ++ "-alt-1.webp" ]) Postcard.all) Theme.all
                    in
                    List.concatMap (\t -> List.map (\e -> Theme.postcardVariants shipped t e == [ base t e ++ ".webp", base t e ++ "-alt-1.webp" ]) Postcard.all) Theme.all
                        |> List.all identity
                        |> Expect.equal True
            ]
        , describe "forMove: coins"
            [ test "gems" <|
                \_ ->
                    [ coinEvents plainPortId Ruby, coinEvents plainPortId Emerald, coinEvents plainPortId Topaz, coinEvents treasurePortId Emerald, coinEvents treasurePortId Topaz ]
                        |> Expect.equal [ [ RubyHaul ], [ EmeraldHaul ], [ TopazHaul ], [ CartagenaDoubleHaul ], [ CartagenaDoubleHaul ] ]
            , test "pirates, the treasure and the treasure map" <|
                \_ ->
                    [ coinEvents plainPortId Pirates, coinEvents plainPortId Treasure, coinEvents plainPortId TreasureMap ]
                        |> Expect.equal [ [ PiratesStealPurse ], [ TreasureFound ], [ TreasureMapClue ] ]
            , test "a blank: the hurricane on its coast, else no card" <|
                \_ -> [ coinEvents hurricaneId Blank, coinEvents plainPortId Blank ] |> Expect.equal [ [ HurricaneStrike ], [] ]
            , test "no coin turned, no move: no card" <|
                \_ -> Postcard.forMove (Game.init 2) (Game.init 2) |> Expect.equal []
            ]
        , describe "forMove: places and travel"
            [ test "Port Royal's bounty, once" <|
                \_ ->
                    ( stepInto (always (Just portRoyalId)) identity |> Maybe.map (List.member PortRoyalBounty)
                    , stepInto (always (Just portRoyalId)) (\g -> { g | bountyClaimed = True }) |> Maybe.map (List.member PortRoyalBounty)
                    )
                        |> Expect.equal ( Just True, Just False )
            , test "the marooning islet is marooned, not a landfall" <|
                \_ -> stepInto (always (Just isletId)) identity |> Expect.equal (Just [ Marooned ])
            , test "the swamp" <|
                \_ ->
                    stepInto (nodeWhere (\_ n -> n.kind == Special Swamp)) identity
                        |> Maybe.map (List.member MangroveTrapped)
                        |> Expect.equal (Just True)
            , test "a port on another island than Tortuga's is a landfall; one on Tortuga's is not" <|
                \_ ->
                    ( stepInto (\g -> nodeWhere (\_ n -> n.kind == RedDot && n.landmass /= homeLandmass g) g) identity
                    , stepInto (\g -> nodeWhere (\_ n -> n.kind == RedDot && n.landmass == homeLandmass g) g) identity
                    )
                        |> Expect.equal ( Just [ IslandLandfall ], Just [] )
            , test "the cove: discovered without the treasure, the win with it" <|
                \_ ->
                    ( stepInto (always (Just coveId)) identity
                    , stepInto (always (Just coveId)) (\g -> { g | hasTreasure = True })
                    )
                        |> Expect.equal ( Just [ PiratesCoveDiscovery ], Just [ TreasureReturned ] )
            , test "leaving a port by sea is the sea voyage" <|
                \_ ->
                    List.range 1 40
                        |> List.filterMap
                            (\seed ->
                                let
                                    g =
                                        bare seed
                                in
                                Map.neighbours Sea Map.homeId g.map
                                    |> List.head
                                    |> Maybe.map (\to -> eventsOf (WalkTo to) (walking 1 g))
                            )
                        |> List.head
                        |> Maybe.map (List.member FirstSeaVoyage)
                        |> Expect.equal (Just True)
            , test "the free sail" <|
                \_ ->
                    List.range 1 40
                        |> List.map bare
                        |> List.filter (\g -> not (List.isEmpty (Map.neighbours Sea Map.homeId g.map)))
                        |> List.head
                        |> Maybe.map (\g -> eventsOf SailFree { g | money = 0 })
                        |> Expect.equal (Just [ FreeSail ])
            , test "a balloon flight" <|
                \_ ->
                    List.range 1 60
                        |> List.filterMap
                            (\seed ->
                                let
                                    g =
                                        bare seed
                                in
                                Map.stoneSlots g.map
                                    |> List.filter (\id -> Map.getNode id g.map |> Maybe.map (\n -> n.kind == RedDot) |> Maybe.withDefault False)
                                    |> List.concatMap (\id -> Map.flightStops id g.map |> List.map (Tuple.pair id))
                                    |> List.head
                                    |> Maybe.map (\( from, to ) -> eventsOf (Fly to) { g | position = from, money = 500 })
                            )
                        |> List.head
                        |> Maybe.map (List.member FirstBalloonFlight)
                        |> Expect.equal (Just True)
            , test "escaping a trap with a 1 or 2; still stuck otherwise" <|
                \_ ->
                    let
                        trapped seed =
                            let
                                g =
                                    bare seed
                            in
                            { g | position = isletId, trap = Just Game.Marooned }

                        results =
                            List.range 1 30
                                |> List.map (\seed -> ( (Game.applyMove RollToEscape (trapped seed)).trap, eventsOf RollToEscape (trapped seed) ))
                    in
                    ( List.filter (\( trap, _ ) -> trap == Nothing) results |> List.all (\( _, events ) -> events == [ EscapedTrap ])
                    , List.filter (\( trap, _ ) -> trap /= Nothing) results |> List.all (\( _, events ) -> events == [])
                    , List.any (\( trap, _ ) -> trap == Nothing) results
                    )
                        |> Expect.equal ( True, True, True )
            , test "the turn limit is the mutiny" <|
                \_ ->
                    let
                        g =
                            Game.init 4
                    in
                    eventsOf EndTurn { g | turn = Game.maxTurns } |> Expect.equal [ Mutiny ]
            ]
        , describe "deck"
            [ test "cards of a move queue in order; the first opens once its picture has loaded" <|
                \_ ->
                    let
                        deck =
                            Postcard.newDeck 1 |> Postcard.add primaryOnly [ FirstSeaVoyage, IslandLandfall, RubyHaul ] |> Postcard.reveal
                    in
                    ( ( Maybe.map .event deck.showing, deck.ready, List.map .event deck.queue ), (Postcard.loaded deck).ready )
                        |> Expect.equal ( ( Just FirstSeaVoyage, False, [ IslandLandfall, RubyHaul ] ), True )
            , test "closing a card opens the next; the last closes the deck" <|
                \_ ->
                    Postcard.newDeck 1
                        |> Postcard.add primaryOnly [ RubyHaul, Marooned ]
                        |> Postcard.reveal
                        |> Postcard.loaded
                        |> Postcard.dismiss
                        |> (\d -> ( ( Maybe.map .event d.showing, d.ready ), (Postcard.dismiss d).showing ))
                        |> Expect.equal ( ( Just Marooned, False ), Nothing )
            , test "each card shows once a game; a later move's cards wait behind the open one" <|
                \_ ->
                    let
                        deck =
                            Postcard.newDeck 1
                                |> Postcard.add primaryOnly [ RubyHaul, RubyHaul ]
                                |> Postcard.reveal
                                |> Postcard.add primaryOnly [ RubyHaul, PiratesStealPurse ]
                                |> Postcard.reveal
                    in
                    ( Maybe.map .event deck.showing, List.map .event deck.queue, deck.seen )
                        |> Expect.equal ( Just RubyHaul, [ PiratesStealPurse ], [ RubyHaul, PiratesStealPurse ] )
            , test "nothing waiting: reveal and loaded open nothing" <|
                \_ ->
                    Postcard.newDeck 1 |> Postcard.reveal |> Postcard.loaded |> Expect.equal (Postcard.newDeck 1)
            , test "an event with no picture gets no card and is not marked seen" <|
                \_ ->
                    Postcard.newDeck 1 |> Postcard.add (always []) [ RubyHaul ] |> Expect.equal (Postcard.newDeck 1)
            ]
        , describe "stamp album"
            [ test "closing a card that was shown adds its stamp; one closed before it loaded adds none" <|
                \_ ->
                    let
                        opened =
                            Postcard.newDeck 1 |> Postcard.add primaryOnly [ RubyHaul ] |> Postcard.reveal
                    in
                    ( Postcard.close [] opened |> Tuple.second
                    , Postcard.close [] (Postcard.loaded opened) |> Tuple.second
                    , Postcard.close [] (Postcard.newDeck 1) |> Tuple.second
                    )
                        |> Expect.equal ( [], [ RubyHaul ], [] )
            , test "closing also closes the card, like dismiss" <|
                \_ ->
                    let
                        deck =
                            Postcard.newDeck 1 |> Postcard.add primaryOnly [ RubyHaul, Marooned ] |> Postcard.reveal |> Postcard.loaded
                    in
                    Postcard.close [] deck |> Tuple.first |> Expect.equal (Postcard.dismiss deck)
            , test "a card that failed to load and was skipped adds no stamp" <|
                \_ ->
                    Postcard.newDeck 1
                        |> Postcard.add primaryOnly [ RubyHaul ]
                        |> Postcard.reveal
                        |> Postcard.failed
                        |> Postcard.close []
                        |> Tuple.second
                        |> Expect.equal []
            , test "a repeat event (a later game's card) adds no second stamp" <|
                \_ ->
                    let
                        shownAndClosed event album =
                            Postcard.newDeck 2 |> Postcard.add primaryOnly [ event ] |> Postcard.reveal |> Postcard.loaded |> Postcard.close album |> Tuple.second
                    in
                    [] |> shownAndClosed RubyHaul |> shownAndClosed Marooned |> shownAndClosed RubyHaul |> Expect.equal [ RubyHaul, Marooned ]
            , test "the album is in the order the stamps were earned" <|
                \_ ->
                    List.foldl Postcard.stamp [] [ Mutiny, IslandLandfall, TopazHaul, IslandLandfall ]
                        |> Expect.equal [ Mutiny, IslandLandfall, TopazHaul ]
            , test "stepping through the album wraps round at both ends" <|
                \_ ->
                    let
                        album =
                            [ RubyHaul, Marooned, Mutiny ]
                    in
                    ( ( Postcard.stepAlbum 1 album Mutiny, Postcard.stepAlbum -1 album RubyHaul, Postcard.stepAlbum 1 album RubyHaul )
                    , ( Postcard.stepAlbum 1 [ RubyHaul ] RubyHaul, Postcard.stepAlbum 1 album TopazHaul )
                    )
                        |> Expect.equal ( ( Just RubyHaul, Just Mutiny, Just Marooned ), ( Just RubyHaul, Nothing ) )
            , test "the album's JSON round-trips, for every event" <|
                \_ ->
                    ( Postcard.decodeAlbum (Postcard.encodeAlbum Postcard.all), Postcard.decodeAlbum (Postcard.encodeAlbum []) )
                        |> Expect.equal ( Just Postcard.all, Just [] )
            , test "the album is stored as a JSON list of slugs" <|
                \_ ->
                    Postcard.encodeAlbum [ RubyHaul, Marooned ] |> Expect.equal "[\"ruby-haul\",\"marooned\"]"
            , test "corrupt album data is rejected" <|
                \_ ->
                    [ "", "null", "{}", "\"ruby-haul\"", "[1,2]", "[\"ruby-haul\",", "not json", "[[\"ruby-haul\"]]" ]
                        |> List.map Postcard.decodeAlbum
                        |> Expect.equal (List.repeat 8 Nothing)
            , test "unknown slugs and repeats in stored data are dropped" <|
                \_ ->
                    Postcard.decodeAlbum "[\"ruby-haul\",\"x-wing\",\"ruby-haul\",\"mutiny\",\"\"]"
                        |> Expect.equal (Just [ RubyHaul, Mutiny ])
            , test "every slug reads back as its event" <|
                \_ ->
                    List.map (Postcard.slug >> Postcard.fromSlug) Postcard.all |> Expect.equal (List.map Just Postcard.all)
            , test "a stamp's picture: the primary card, else the first alternative, else none" <|
                \_ ->
                    let
                        shipped =
                            [ "postcards/moon/emerald-haul-landscape-alt-2.webp"
                            , "postcards/moon/emerald-haul-landscape-alt-1.webp"
                            , "postcards/moon/ruby-haul-landscape-alt-1.webp"
                            , "postcards/moon/ruby-haul-landscape.webp"
                            ]
                    in
                    ( Theme.albumPicture shipped Theme.moon RubyHaul
                    , Theme.albumPicture shipped Theme.moon EmeraldHaul
                    , ( Theme.albumPicture shipped Theme.moon TopazHaul, Theme.albumPicture shipped Theme.pirate RubyHaul )
                    )
                        |> Expect.equal
                            ( Just "postcards/moon/ruby-haul-landscape.webp"
                            , Just "postcards/moon/emerald-haul-landscape-alt-1.webp"
                            , ( Nothing, Nothing )
                            )
            , test "every event has a Finnish stamp name inside its card label" <|
                \_ ->
                    Postcard.all
                        |> List.all (\e -> Postcard.name e /= "" && Postcard.label e == "Postikortti: " ++ Postcard.name e)
                        |> Expect.equal True
            ]
        ]
