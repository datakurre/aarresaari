module PostcardTest exposing (suite)

import Dict
import Expect
import Game exposing (Move(..), Phase(..))
import Map exposing (Kind(..), SpecialPlace(..), Transport(..))
import Postcard exposing (Event(..))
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
                            Postcard.emptyDeck |> Postcard.add [ FirstSeaVoyage, IslandLandfall, RubyHaul ] |> Postcard.reveal
                    in
                    ( ( deck.showing, deck.ready, deck.queue ), (Postcard.loaded deck).ready )
                        |> Expect.equal ( ( Just FirstSeaVoyage, False, [ IslandLandfall, RubyHaul ] ), True )
            , test "closing a card opens the next; the last closes the deck" <|
                \_ ->
                    Postcard.emptyDeck
                        |> Postcard.add [ RubyHaul, Marooned ]
                        |> Postcard.reveal
                        |> Postcard.loaded
                        |> Postcard.dismiss
                        |> (\d -> ( ( d.showing, d.ready ), (Postcard.dismiss d).showing ))
                        |> Expect.equal ( ( Just Marooned, False ), Nothing )
            , test "each card shows once a game; a later move's cards wait behind the open one" <|
                \_ ->
                    let
                        deck =
                            Postcard.emptyDeck
                                |> Postcard.add [ RubyHaul, RubyHaul ]
                                |> Postcard.reveal
                                |> Postcard.add [ RubyHaul, PiratesStealPurse ]
                                |> Postcard.reveal
                    in
                    ( deck.showing, deck.queue, deck.seen )
                        |> Expect.equal ( Just RubyHaul, [ PiratesStealPurse ], [ RubyHaul, PiratesStealPurse ] )
            , test "nothing waiting: reveal and loaded open nothing" <|
                \_ ->
                    Postcard.emptyDeck |> Postcard.reveal |> Postcard.loaded |> Expect.equal Postcard.emptyDeck
            ]
        ]
