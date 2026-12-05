module Game exposing
    ( Model
    , Move(..)
    , Phase(..)
    , Trap(..)
    , Walk
    , airCost
    , applyMove
    , bountyAmount
    , destinationPath
    , destinations
    , formatMoney
    , hurricaneSkipTurns
    , init
    , initStyled
    , initWithMap
    , isGameOver
    , isLost
    , isWon
    , maxTurns
    , moveOptions
    , reachableRoutes
    , revealStone
    , rollDie
    , seaCost
    , startMoney
    , tryMove
    , walkPaths
    )

{-| Pure game core of Aarrekartta: a single-player, Caribbean pirate
adaptation of Afrikan tähti (Peliko). No UI, no global randomness: the
`Random.Seed` is threaded through the `Model`.

Turn flow for the UI: `moveOptions model` lists every legal move; feed the
chosen one to `applyMove`. A rolling move (`Throw`, `SailFree`) starts a
`Walking` phase: the player picks one of `destinations model` and `WalkTo id`
walks its whole path (`destinationPath`); a thrown walk cannot be stopped
early. `log` holds
Finnish event messages, newest first.


## Deviations from the Afrikan tähti rules (RulesPal numbers used)

  - Theme: Caribbean, see `Map` for the place mapping (Tortuga/cove = Tangier/
    Cairo, Port Royal = Cape Town, Cartagena = Gold Coast, Hurrikaaniranta =
    Slave Coast, Autiosaari = St. Helena, Mangrovesuo = Sahara).
  - Goal: the Star of Africa is replaced by **Aarressaaren aarre** (Treasure
    Island's treasure); it works exactly like the Star.
  - Currency: euros, shown as "300 €". Start 300, sea 100, air 500, topaz
    300, emerald 500, ruby 1000, Port Royal bounty 500.
  - Single player only; no rival race, no banknote denominations.
  - Coins: EVERY node except the two starts holds a face-down coin (path dots
    too), see `Stone.forSlots` for the mix (one treasure). Only the coin
    where a move ENDS is turned, for free (the steps walked through keep
    their coins face down); a turned coin is gone, so no coin is turned
    twice. Buying a coin for 100 and "roll 4-6 to turn it" are dropped:
    every move's end already turns the coin.
  - Movement: `Throw` rolls the die and the game lists the DESTINATIONS
    exactly that many steps away along a simple path (no node twice in a
    walk, so no reversing). The player picks one and the piece walks its
    whole path (`WalkTo`); there are no choices on the way. Each destination
    has one path: the first one found in the map's route order, so it is
    deterministic. Named places (red dots, starts, specials) and swamp dots
    do NOT stop a walk: it passes through them, and only the node where the
    walk ends counts (coin, trap, bounty, win). The only early end is a dead
    end: if no path of the full length exists (the route is blocked, e.g. a
    broke player cannot take to the sea), the longest possible paths are
    offered. At a named place the path keeps to the walk's transport.
  - RULE CHANGE (Aarrekartta): TRANSPORT SWITCH AT A PORT. A walk keeps the
    transport (land or sea) of its first step, but at a port it passes it
    switches to the other one when its own transport cannot use the
    remaining steps (so a throw is not wasted on a small island). Path dots
    only have routes of one kind, so switching is only possible at a port;
    leaving the port by sea costs the sea fee.
  - Sea fee: 100, charged whenever a walk leaves a port by sea (the start
    port or one it passes); without 100 € a walk cannot take to the sea
    there. Continuing from a sea dot on a later turn is free.
  - RULE CHANGE (Aarrekartta): FULL WALK ALWAYS. If the purse cannot pay for a
    path of the full die value (e.g. 0 € on a small island), the sea fee is
    waived for that walk, so every throw walks its full value.
  - No money (< 100) at a port with sea routes: `SailFree` lets you sail up
    to 2 sea steps without rolling or paying (the RulesPal "move 2 spaces"
    rule): its destinations are 1 or 2 sea steps away.
  - Air: hot-air balloon ("ilmapallo") from a port to an air-linked port for
    500, no die. Air routes are sparse and only between ports. The coin at the
    landing port is turned too.
  - Horseshoe: no race in single player, so it is a clue: it reveals the
    identity of one random still-hidden coin (stored in `known`).
  - Merirosvot (pirates, the old robber): take all your money.
  - Port Royal: +500 on the first arrival only.
  - Cartagena: gems found there pay double.
  - Hurrikaaniranta: a blank found there makes you skip 3 turns.
  - Autiosaari and Mangrovesuo: arriving traps you; each turn you roll, and
    1-2 frees you (the turn ends; you move next turn). From Autiosaari you may
    also fly away if you can afford it.
  - Win: bring the treasure to Tortuga or Merirosvojen poukama. A walk that
    reaches one of them with the treasure ends there and wins at once, even
    with steps left (the only other early end of a walk).
  - Fail state: after `maxTurns` (150) turns the game is lost ("the crew
    mutinies"). There is no other loss; pirates only empty your purse.
  - In `Planning` the player may always pass (`EndTurn`); a picked path is
    always walked to its end.

-}

import Dict exposing (Dict)
import Map exposing (Kind(..), Map, SpecialPlace(..), Transport(..))
import Random
import Stone exposing (Effect(..), Stone)



-- CONSTANTS


{-| Starting money.
-}
startMoney : Int
startMoney =
    300


{-| Fee for leaving a port by sea.
-}
seaCost : Int
seaCost =
    100


{-| Fee for a balloon flight.
-}
airCost : Int
airCost =
    500


{-| Port Royal bounty on first arrival.
-}
bountyAmount : Int
bountyAmount =
    500


{-| Turns skipped after a blank on the hurricane coast.
-}
hurricaneSkipTurns : Int
hurricaneSkipTurns =
    3


{-| Turn limit; exceeding it loses the game.
-}
maxTurns : Int
maxTurns =
    150


{-| Steps of a free sail.
-}
freeSailSteps : Int
freeSailSteps =
    2



-- TYPES


{-| One possible next step of a walk.
-}
type alias Step =
    { node : Int
    , transport : Transport
    }


{-| A walk in progress.

  - `roll`: the die result (`Nothing` for a free sail).
  - `remaining`: steps still allowed.
  - `transport`: the kind of the last step (a free sail is `Sea` from the start).
  - `path`: nodes of this walk, newest first; the last one is where it began.
  - `feeWaived`: the sea is free on this walk (see the sea fee rule).

-}
type alias Walk =
    { roll : Maybe Int
    , remaining : Int
    , transport : Maybe Transport
    , path : List Int
    , feeWaived : Bool
    }


{-| Where in the turn the game is.

  - `Planning`: start of a turn, choose what to do.
  - `Walking`: the die was thrown (or a free sail granted); step on.
  - `Won` / `Lost`: game finished.

-}
type Phase
    = Planning
    | Walking Walk
    | Won
    | Lost


{-| Being stuck somewhere until a 1 or 2 is rolled.
-}
type Trap
    = Marooned
    | InSwamp


{-| Every action the player can take.

  - `Throw`: roll the die and start a walk.
  - `SailFree`: no money at a port, sail up to 2 sea steps without rolling.
  - `Fly id`: balloon to an air-linked port for `airCost`.
  - `WalkTo id`: walk the whole path to one of `destinations` (after a
    throw or a free sail).
  - `RollToEscape`: roll to escape a trap; 1-2 frees you.
  - `EndTurn`: pass while `Planning`, or wait out a skipped turn.

-}
type Move
    = Throw
    | SailFree
    | Fly Int
    | WalkTo Int
    | RollToEscape
    | EndTurn


{-| The game state. The record is exposed so the UI can read anything it
needs; change it only through `applyMove`.

  - `stones`: face-down coins still on the map, by node id.
  - `known`: face-down coins the player has learned about (horseshoe clues).
  - `turned`: coins turned so far, by the node they lay on.
  - `collected`: the nodes of the turned coins, newest first (turn order).
  - `lastTurned`: the node whose coin was turned most recently.
  - `log`: Finnish event messages, newest first.

-}
type alias Model =
    { map : Map
    , position : Int
    , money : Int
    , stones : Dict Int Stone
    , known : Dict Int Stone
    , turned : Dict Int Stone
    , collected : List Int
    , lastTurned : Maybe Int
    , hasTreasure : Bool
    , phase : Phase
    , trap : Maybe Trap
    , skipTurns : Int
    , bountyClaimed : Bool
    , turn : Int
    , lastRoll : Maybe Int
    , seed : Random.Seed
    , log : List String
    }



-- INIT


{-| Start a new game: generate the map from the seed and place the coins.
-}
init : Int -> Model
init =
    initStyled Map.IslandsInSea


{-| Start a new game with the map drawn in a given style (the same map and
coins for the same seed, whatever the style).
-}
initStyled : Map.Style -> Int -> Model
initStyled style seedValue =
    let
        ( gameSeed, _ ) =
            Random.step Random.independentSeed (Random.initialSeed (seedValue + 1))
    in
    initWithMap (Map.generateWith style seedValue) gameSeed


{-| Start a new game on a given map with a given seed.
-}
initWithMap : Map -> Random.Seed -> Model
initWithMap map seed0 =
    let
        slots =
            Map.stoneSlots map

        coins =
            Stone.forSlots (List.length slots)

        ( keys, seed1 ) =
            Random.step (Random.list (List.length coins) (Random.float 0 1)) seed0

        shuffled =
            List.map2 Tuple.pair keys coins
                |> List.sortBy Tuple.first
                |> List.map Tuple.second
    in
    { map = map
    , position = Map.homeId
    , money = startMoney
    , stones = Dict.fromList (List.map2 Tuple.pair slots shuffled)
    , known = Dict.empty
    , turned = Dict.empty
    , collected = []
    , lastTurned = Nothing
    , hasTreasure = False
    , phase = Planning
    , trap = Nothing
    , skipTurns = 0
    , bountyClaimed = False
    , turn = 1
    , lastRoll = Nothing
    , seed = seed1
    , log =
        [ "Tervetuloa Tortugaan! Etsi Aarressaaren aarre ja tuo se takaisin Tortugaan tai Merirosvojen poukamaan. Kukkarossasi on "
            ++ formatMoney startMoney
            ++ "."
        ]
    }



-- QUERIES


{-| Has the game been won?
-}
isWon : Model -> Bool
isWon model =
    model.phase == Won


{-| Has the game been lost (turn limit)?
-}
isLost : Model -> Bool
isLost model =
    model.phase == Lost


{-| Is the game finished (won or lost)?
-}
isGameOver : Model -> Bool
isGameOver model =
    isWon model || isLost model


{-| Format an amount of money in Finnish style ("300 €").
-}
formatMoney : Int -> String
formatMoney amount =
    String.fromInt amount ++ " €"


kindOf : Int -> Model -> Kind
kindOf id model =
    Map.getNode id model.map |> Maybe.map .kind |> Maybe.withDefault LandPath


currentKind : Model -> Kind
currentKind model =
    kindOf model.position model


placeName : Int -> Model -> String
placeName id model =
    Map.nodeName id model.map



-- RANDOMNESS


{-| Roll a six-sided die using the model's seed.
-}
rollDie : Model -> ( Int, Model )
rollDie model =
    let
        ( value, seed ) =
            Random.step (Random.int 1 6) model.seed
    in
    ( value, { model | seed = seed, lastRoll = Just value } )



-- WALKS


{-| Transport kinds the next step of a walk may use. A free sail is sea only.
Leaving a port by sea needs the sea fee. (A path dot only has routes of one
kind, so a walk can switch between land and sea only at a port.)
-}
walkTransports : Model -> Walk -> List Transport
walkTransports model walk =
    if walk.roll == Nothing then
        [ Sea ]

    else if Map.isStop (currentKind model) && model.money < seaCost && not walk.feeWaived then
        [ Land ]

    else
        [ Land, Sea ]


{-| Land and sea neighbours of a node.
-}
surfaceNeighbours : Map -> Int -> List Int
surfaceNeighbours map node =
    Map.neighbours Land node map ++ Map.neighbours Sea node map


{-| Adjacent nodes the walk may physically step to (right transport, not yet
walked).
-}
rawSteps : Model -> Walk -> List Step
rawSteps model walk =
    if walk.remaining <= 0 then
        []

    else
        walkTransports model walk
            |> List.concatMap
                (\t ->
                    Map.neighbours t model.position model.map
                        |> List.filter (\n -> not (List.member n walk.path))
                        |> List.map (\n -> { node = n, transport = t })
                )
            |> List.foldr
                (\step acc ->
                    if List.any (\s -> s.node == step.node) acc then
                        acc

                    else
                        step :: acc
                )
                []


{-| Can a walk standing on `node` (with `path` walked, `left` steps to go and
`money` in the purse) still use all its steps along a simple path? Named
places and swamp dots do not stop a walk; leaving a port by sea needs (and
spends) the sea fee.
-}
completes : Map -> Int -> List Int -> Int -> Int -> Bool
completes map money path node left =
    let
        atPort =
            Map.getNode node map |> Maybe.map (.kind >> Map.isStop) |> Maybe.withDefault False

        onward transport =
            Map.neighbours transport node map |> List.filter (\n -> not (List.member n path))

        byLand =
            onward Land |> List.any (\n -> completes map money (n :: path) n (left - 1))

        bySea =
            if atPort && money < seaCost then
                False

            else
                onward Sea
                    |> List.any
                        (\n ->
                            completes map
                                (if atPort then
                                    money - seaCost

                                 else
                                    money
                                )
                                (n :: path)
                                n
                                (left - 1)
                        )
    in
    left <= 0 || byLand || bySea


{-| The legal next steps: those from which the walk can still use every
remaining step. At a named place passed mid-walk these are all the routes
leaving it on the walk's transport; the other transport only when the walk's
own cannot use the remaining steps. Only when no step can finish (the route
is blocked) are the plain adjacent steps offered, and the walk ends where it gets stuck. A free
sail is "up to 2", so any adjacent sea step is fine there.
-}
stepsOf : Model -> Walk -> List Step
stepsOf model walk =
    let
        raw =
            rawSteps model walk

        full =
            List.filter (\s -> completes model.map (moneyAfter s) (s.node :: walk.path) s.node (walk.remaining - 1)) raw

        moneyAfter s =
            if walk.feeWaived then
                -- the sea is free on this walk: plenty for any port
                seaCost * 100

            else if s.transport == Sea && Map.isStop (currentKind model) then
                model.money - seaCost

            else
                model.money

        -- at a port mid-walk, keep to the walk's transport when that works
        sameKind =
            List.filter (\s -> Just s.transport == walk.transport) full
    in
    if List.isEmpty full || walk.roll == Nothing then
        raw

    else if List.isEmpty sameKind then
        full

    else
        sameKind


{-| Every way the walk in progress can still go under the step rules: each
path (from the current position) ends exactly the remaining steps away, or
at a dead end. Paths list node ids, starting with the current position.
-}
walkPaths : Model -> List (List Int)
walkPaths model =
    case model.phase of
        Walking walk ->
            stepsOf model walk
                |> List.concatMap
                    (\st ->
                        -- follow the real step rules (pure, on a copy of the game)
                        case walkPaths (takeStep st.node walk model) of
                            [] ->
                                [ [ st.node ] ]

                            rests ->
                                rests
                    )
                |> List.map (\rest -> model.position :: rest)

        _ ->
            []


{-| The destinations of the walk in progress, each with the ONE path the
piece walks to it (starting at the current position). A thrown walk uses
exactly the die value; if no such path exists (the route is blocked) the
longest possible paths are offered. A free sail ("up to 2") may end after 1
or 2 steps. When several paths reach the same node the first one found is
used (the order of the map's routes), so the choice is deterministic.
-}
routesTo : Model -> List ( Int, List Int )
routesTo model =
    case model.phase of
        Walking walk ->
            let
                full =
                    walkPaths model

                candidates =
                    case walk.roll of
                        Nothing ->
                            full
                                |> List.concatMap (\p -> List.map (\k -> List.take k p) (List.range 2 (List.length p)))

                        Just _ ->
                            let
                                longest =
                                    List.map List.length full |> List.maximum |> Maybe.withDefault 0

                                -- with the treasure, a path into a goal port ends (and wins) there
                                winning p =
                                    model.hasTreasure
                                        && (List.reverse p |> List.head |> Maybe.map (\id -> kindOf id model == Start))
                                        == Just True
                            in
                            List.filter (\p -> List.length p == longest || winning p) full
            in
            List.foldl
                (\path acc ->
                    case List.reverse path |> List.head of
                        Just dest ->
                            if List.any (\( d, _ ) -> d == dest) acc then
                                acc

                            else
                                acc ++ [ ( dest, path ) ]

                        Nothing ->
                            acc
                )
                []
                candidates

        _ ->
            []


{-| Where the walk in progress can end (tap one to walk its whole path).
-}
destinations : Model -> List Int
destinations model =
    List.map Tuple.first (routesTo model)


{-| The path (node ids, from the current position) walked to a destination.
-}
destinationPath : Model -> Int -> Maybe (List Int)
destinationPath model dest =
    routesTo model |> List.filter (\( d, _ ) -> d == dest) |> List.head |> Maybe.map Tuple.second


{-| Every route segment (pair of node ids) on the destinations' paths.
-}
reachableRoutes : Model -> List ( Int, Int )
reachableRoutes model =
    routesTo model
        |> List.concatMap (\( _, path ) -> List.map2 Tuple.pair path (List.drop 1 path))
        |> unique


unique : List a -> List a
unique =
    List.foldr
        (\x acc ->
            if List.member x acc then
                acc

            else
                x :: acc
        )
        []


freshWalk : Model -> Walk
freshWalk model =
    { roll = Nothing, remaining = 0, transport = Nothing, path = [ model.position ], feeWaived = False }



-- MOVE OPTIONS


{-| All moves that are legal right now.
-}
moveOptions : Model -> List Move
moveOptions model =
    case model.phase of
        Won ->
            []

        Lost ->
            []

        Walking _ ->
            List.map (Tuple.first >> WalkTo) (routesTo model)

        Planning ->
            if model.skipTurns > 0 then
                [ EndTurn ]

            else
                case model.trap of
                    Just Marooned ->
                        RollToEscape :: flyOptions model

                    Just InSwamp ->
                        [ RollToEscape ]

                    Nothing ->
                        planningOptions model


planningOptions : Model -> List Move
planningOptions model =
    let
        canWalk =
            not (List.isEmpty (stepsOf model { remaining = 1, roll = Just 1, transport = Nothing, path = [ model.position ], feeWaived = False }))

        throw =
            if canWalk then
                [ Throw ]

            else
                []

        sailFree =
            if
                Map.isStop (currentKind model)
                    && model.money
                    < seaCost
                    && not (List.isEmpty (Map.neighbours Sea model.position model.map))
            then
                [ SailFree ]

            else
                []
    in
    throw ++ sailFree ++ flyOptions model ++ [ EndTurn ]


flyOptions : Model -> List Move
flyOptions model =
    if Map.isStop (currentKind model) && model.money >= airCost then
        Map.neighbours Air model.position model.map |> List.map Fly

    else
        []



-- APPLYING MOVES


{-| Apply a move; illegal moves leave the model unchanged.
-}
applyMove : Move -> Model -> Model
applyMove move model =
    tryMove move model |> Result.withDefault model


{-| Apply a move, or explain (in Finnish) why it is not allowed.
-}
tryMove : Move -> Model -> Result String Model
tryMove move model =
    if List.member move (moveOptions model) then
        Ok (apply move model)

    else if isGameOver model then
        Err "Peli on päättynyt."

    else
        case move of
            Fly _ ->
                if model.money < airCost then
                    Err ("Rahat eivät riitä ilmapalloon (" ++ formatMoney airCost ++ ").")

                else
                    Err "Et voi lentää sinne nyt."

            WalkTo _ ->
                Err "Et voi kulkea sinne nyt."

            _ ->
                Err "Siirto ei ole sallittu nyt."


apply : Move -> Model -> Model
apply move model =
    case move of
        Throw ->
            let
                ( roll, rolled ) =
                    rollDie model

                base =
                    freshWalk rolled

                walk =
                    { base | roll = Just roll, remaining = roll }

                -- can the purse reach a path of the full length?
                fullLength =
                    walkPaths { rolled | phase = Walking walk }
                        |> List.any (\p -> List.length p == roll + 1)
            in
            { rolled | phase = Walking { walk | feeWaived = not fullLength } }
                |> addLog ("Heitit nopalla " ++ String.fromInt roll ++ ". Valitse määränpää.")

        SailFree ->
            let
                base =
                    freshWalk model
            in
            { model | phase = Walking { base | remaining = freeSailSteps, transport = Just Sea } }
                |> addLog "Kukkarosi on tyhjä, mutta kalastajat vievät sinut enintään 2 askelta merellä."

        Fly id ->
            { model | money = model.money - airCost, trap = Nothing, position = id }
                |> addLog ("Lensit ilmapallolla paikkaan " ++ placeName id model ++ " (" ++ formatMoney airCost ++ ").")
                |> revealStone
                |> arrive id

        WalkTo dest ->
            case destinationPath model dest of
                Just path ->
                    let
                        walked =
                            List.foldl
                                (\id m ->
                                    case m.phase of
                                        Walking w ->
                                            takeStep id w m

                                        _ ->
                                            m
                                )
                                model
                                (List.drop 1 path)
                    in
                    case walked.phase of
                        Walking _ ->
                            -- a free sail ended before its 2 steps
                            arrive walked.position (revealStone walked)

                        _ ->
                            walked

                Nothing ->
                    model

        RollToEscape ->
            let
                ( roll, rolled ) =
                    rollDie model
            in
            if roll <= 2 then
                { rolled | trap = Nothing }
                    |> addLog ("Heitit " ++ String.fromInt roll ++ " ja pääsit vapaaksi! Voit jatkaa seuraavalla vuorolla.")
                    |> endTurn

            else
                rolled
                    |> addLog ("Heitit " ++ String.fromInt roll ++ ". Olet yhä jumissa.")
                    |> endTurn

        EndTurn ->
            if model.skipTurns > 0 then
                { model | skipTurns = model.skipTurns - 1 }
                    |> addLog ("Odotat hurrikaanin laantumista. Vuoroja jäljellä: " ++ String.fromInt (model.skipTurns - 1) ++ ".")
                    |> endTurn

            else
                endTurn model


{-| One step of a walk: pay the sea fee if the walk leaves a port by sea and
move. Intermediate steps leave their coins face down; when the walk ends
(all steps used, or at a dead end) the coin there is turned.
-}
takeStep : Int -> Walk -> Model -> Model
takeStep id walk model =
    let
        transport =
            stepsOf model walk
                |> List.filter (\s -> s.node == id)
                |> List.head
                |> Maybe.map .transport
                |> Maybe.withDefault Land

        paid =
            if walk.roll /= Nothing && not walk.feeWaived && transport == Sea && Map.isStop (currentKind model) then
                { model | money = model.money - seaCost }
                    |> addLog ("Maksoit laivamatkasta " ++ formatMoney seaCost ++ ".")

            else
                model

        walked =
            { walk | remaining = walk.remaining - 1, transport = Just transport, path = id :: walk.path }

        moved =
            { paid | position = id, phase = Walking walked }
    in
    if model.hasTreasure && kindOf id model == Start then
        -- carrying the treasure into a goal port wins at once, mid-walk too
        arrive id moved

    else if List.isEmpty (stepsOf moved walked) then
        -- all steps used (or the route is blocked); only the end coin is turned
        arrive id (revealStone moved)

    else
        moved


{-| Resolve the end of a move at a node (the coin there is already turned).
-}
arrive : Int -> Model -> Model
arrive id model =
    let
        moved =
            { model | position = id, phase = Planning }

        kind =
            kindOf id model

        named =
            if Map.isStop kind then
                addLog ("Saavuit paikkaan " ++ placeName id model ++ ".") moved

            else
                moved
    in
    case kind of
        Start ->
            if model.hasTreasure then
                { named | phase = Won }
                    |> addLog "Toit Aarressaaren aarteen turvaan! Voitit pelin!"

            else
                endTurn named

        Special Bounty ->
            if named.bountyClaimed then
                endTurn named

            else
                { named | money = named.money + bountyAmount, bountyClaimed = True }
                    |> addLog ("Kuvernööri maksoi kaapparipalkkion: " ++ formatMoney bountyAmount ++ "!")
                    |> endTurn

        Special Swamp ->
            { named | trap = Just InSwamp }
                |> addLog "Jouduit mangrovesuohon! Pääset pois heittämällä 1 tai 2."
                |> endTurn

        Island ->
            { named | trap = Just Marooned }
                |> addLog "Jäit autiosaarelle! Pääset pois heittämällä 1 tai 2 (tai lentämällä)."
                |> endTurn

        _ ->
            endTurn named


{-| Turn over the coin where the player stands and apply its effect. Does
nothing if there is no face-down coin here. Does not end the turn.
-}
revealStone : Model -> Model
revealStone model =
    case Dict.get model.position model.stones of
        Nothing ->
            model

        Just stone ->
            let
                kind =
                    currentKind model

                base =
                    { model
                        | stones = Dict.remove model.position model.stones
                        , known = Dict.remove model.position model.known
                        , turned = Dict.insert model.position stone model.turned
                        , collected = model.position :: model.collected
                        , lastTurned = Just model.position
                    }
            in
            case Stone.effect stone of
                GainMoney amount ->
                    let
                        total =
                            if kind == Special TreasurePort then
                                amount * 2

                            else
                                amount

                        note =
                            if total /= amount then
                                " Cartagenassa jalokivi on kaksinkertaisen arvoinen!"

                            else
                                ""
                    in
                    { base | money = base.money + total }
                        |> addLog ("Löysit: " ++ Stone.name stone ++ "! Saat " ++ formatMoney total ++ "." ++ note)

                LoseAllMoney ->
                    { base | money = 0 }
                        |> addLog "Merirosvot veivät kaikki rahasi."

                FindTreasure ->
                    { base | hasTreasure = True }
                        |> addLog "Löysit Aarressaaren aarteen! Vie se Tortugaan tai Merirosvojen poukamaan."

                Clue ->
                    giveClue base

                NoEffect ->
                    if kind == Special HurricaneCoast then
                        { base | skipTurns = hurricaneSkipTurns }
                            |> addLog ("Tyhjä kolikko, ja hurrikaani iskee! Menetät " ++ String.fromInt hurricaneSkipTurns ++ " vuoroa.")

                    else
                        addLog "Kolikko oli tyhjä." base


giveClue : Model -> Model
giveClue model =
    let
        unknown =
            Dict.toList model.stones
                |> List.filter (\( id, _ ) -> not (Dict.member id model.known))
    in
    case unknown of
        [] ->
            addLog "Löysit hevosenkengän. Se tuo onnea!" model

        first :: _ ->
            let
                ( index, seed ) =
                    Random.step (Random.int 0 (List.length unknown - 1)) model.seed

                ( id, stone ) =
                    List.drop index unknown |> List.head |> Maybe.withDefault first
            in
            { model | seed = seed, known = Dict.insert id stone model.known }
                |> addLog
                    ("Löysit hevosenkengän! Vanha merikarhu kuiskaa: paikassa "
                        ++ placeName id model
                        ++ " on "
                        ++ Stone.name stone
                        ++ "."
                    )


endTurn : Model -> Model
endTurn model =
    if model.turn >= maxTurns then
        { model | phase = Lost }
            |> addLog "Miehistö kyllästyi etsintään ja nousi kapinaan. Peli päättyi."

    else
        { model | turn = model.turn + 1, phase = Planning }


addLog : String -> Model -> Model
addLog message model =
    { model | log = message :: model.log }
