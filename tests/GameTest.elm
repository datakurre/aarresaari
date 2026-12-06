module GameTest exposing (suite)

import Dict
import Expect
import Game exposing (Move(..), Phase(..))
import Map exposing (Kind(..), SpecialPlace(..), Transport(..))
import Stone exposing (Stone(..))
import Test exposing (Test, describe, test)


{-| Ids fixed by Map's renumbering.
-}
coveId : Int
coveId =
    1


treasurePortId : Int
treasurePortId =
    4


hurricaneId : Int
hurricaneId =
    5


plainPortId : Int
plainPortId =
    6


standAt : Int -> Game.Model -> Game.Model
standAt id model =
    { model | position = id, phase = Planning, trap = Nothing }


withStone : Int -> Stone -> Game.Model -> Game.Model
withStone id stone model =
    { model | position = id, stones = Dict.singleton id stone }


{-| Put the game into a fresh walk of `steps` steps from where it stands.
-}
walking : Int -> Game.Model -> Game.Model
walking steps model =
    { model | phase = Walking { roll = Just steps, remaining = steps, transport = Nothing, path = [ model.position ] } }


kindOf : Game.Model -> Int -> Maybe Kind
kindOf g id =
    Map.getNode id g.map |> Maybe.map .kind


{-| First game (over a range of seeds) with a node matching the predicate,
standing on that node.
-}
findNode : (Game.Model -> Map.Node -> Bool) -> Maybe ( Game.Model, Map.Node )
findNode predicate =
    List.range 1 60
        |> List.filterMap
            (\s ->
                let
                    g =
                        Game.init s
                in
                Map.nodeList g.map
                    |> List.filter (predicate g)
                    |> List.head
                    |> Maybe.map (\n -> ( standAt n.id g, n ))
            )
        |> List.head


findPort : (Game.Model -> Map.Node -> Bool) -> Maybe ( Game.Model, Map.Node )
findPort predicate =
    findNode (\g n -> Map.isStop n.kind && n.kind /= Island && predicate g n)


seaPort : Maybe ( Game.Model, Map.Node )
seaPort =
    findPort (\g n -> not (List.isEmpty (Map.neighbours Sea n.id g.map)))


{-| A land path dot with another land path dot next to it.
-}
pathPair : Maybe ( Game.Model, ( Int, Int ) )
pathPair =
    findNode
        (\g n ->
            n.kind == LandPath && List.any (\m -> kindOf g m == Just LandPath) (Map.neighbours Land n.id g.map)
        )
        |> Maybe.andThen
            (\( g, n ) ->
                Map.neighbours Land n.id g.map
                    |> List.filter (\m -> kindOf g m == Just LandPath)
                    |> List.head
                    |> Maybe.map (\m -> ( g, ( n.id, m ) ))
            )


{-| A path dot next to a port (land).
-}
dotNextToPort : Maybe ( Game.Model, ( Int, Int ) )
dotNextToPort =
    findNode
        (\g n ->
            n.kind == LandPath && List.any (\m -> kindOf g m == Just RedDot) (Map.neighbours Land n.id g.map)
        )
        |> Maybe.andThen
            (\( g, n ) ->
                Map.neighbours Land n.id g.map
                    |> List.filter (\m -> kindOf g m == Just RedDot)
                    |> List.head
                    |> Maybe.map (\m -> ( g, ( n.id, m ) ))
            )


airPort : Maybe ( Game.Model, Map.Node )
airPort =
    findPort
        (\g n ->
            Map.flightStops n.id g.map
                |> List.any (\t -> kindOf g t == Just RedDot)
        )


airTarget : Game.Model -> Int -> Int
airTarget g from =
    Map.flightStops from g.map
        |> List.filter (\t -> kindOf g t == Just RedDot)
        |> List.head
        |> Maybe.withDefault -1


isWalking : Game.Model -> Bool
isWalking g =
    case g.phase of
        Walking _ ->
            True

        _ ->
            False


remaining : Game.Model -> Maybe Int
remaining g =
    case g.phase of
        Walking w ->
            Just w.remaining

        _ ->
            Nothing


{-| The path walked to a destination (empty if it is not one).
-}
pathTo : Game.Model -> Int -> List Int
pathTo g dest =
    Game.destinationPath g dest |> Maybe.withDefault []


{-| Throw, then walk to the first destination; return the roll, the number
of steps walked, and the game after the walk.
-}
throwAndWalk : Game.Model -> ( Int, Int, Game.Model )
throwAndWalk g0 =
    let
        thrown =
            Game.applyMove Throw g0

        dest =
            Game.destinations thrown |> List.head |> Maybe.withDefault -1
    in
    ( Maybe.withDefault 0 thrown.lastRoll, List.length (pathTo thrown dest) - 1, Game.applyMove (WalkTo dest) thrown )


{-| Thrown games (one per seed) and walks of 4 from every red dot, for
searching interesting paths.
-}
walksOfFour : List Game.Model
walksOfFour =
    List.range 1 8
        |> List.concatMap
            (\seed ->
                let
                    g0 =
                        Game.init seed
                in
                Map.nodeList g0.map
                    |> List.filter (\n -> n.kind == RedDot)
                    |> List.map (\n -> walking 4 { g0 | position = n.id })
            )


unique : List comparable -> List comparable
unique =
    List.foldr
        (\x acc ->
            if List.member x acc then
                acc

            else
                x :: acc
        )
        []


takeWhile : (a -> Bool) -> List a -> List a
takeWhile ok list =
    case list of
        x :: rest ->
            if ok x then
                x :: takeWhile ok rest

            else
                []

        [] ->
            []


isStopId : Game.Model -> Int -> Bool
isStopId g id =
    Maybe.map Map.isStop (kindOf g id) == Just True


{-| Play a game choosing options deterministically; collect any invariant
violations.
-}
playthrough : Int -> List String
playthrough =
    playthroughFrom Game.init


{-| `playthrough` from a game made by `start` (for example at a map scale).
-}
playthroughFrom : (Int -> Game.Model) -> Int -> List String
playthroughFrom start seed =
    let
        coinCount g =
            Dict.size g.stones + Dict.size g.turned

        total =
            coinCount (start seed)

        go steps model errors =
            if steps <= 0 || Game.isGameOver model then
                errors

            else
                let
                    options =
                        Game.moveOptions model

                    pick =
                        options
                            |> List.drop (modBy (max 1 (List.length options)) (steps * 7 + model.turn))
                            |> List.head

                    newErrors =
                        (if model.money < 0 then
                            [ "negative money" ]

                         else
                            []
                        )
                            ++ (if List.isEmpty options then
                                    [ "no options" ]

                                else
                                    []
                               )
                            ++ (if coinCount model /= total then
                                    [ "coin lost or duplicated" ]

                                else
                                    []
                               )
                            ++ (case model.phase of
                                    Walking w ->
                                        if w.remaining < 0 then
                                            [ "negative remaining" ]

                                        else
                                            []

                                    _ ->
                                        []
                               )
                in
                case pick of
                    Just move ->
                        case Game.tryMove move model of
                            Ok next ->
                                go (steps - 1) next (newErrors ++ errors)

                            Err e ->
                                e :: errors

                    Nothing ->
                        newErrors ++ errors
    in
    go 600 (start seed) []


suite : Test
suite =
    describe "Game"
        [ describe "init"
            [ test "starts at Tortuga with 300 and a coin on every node but the starts, one treasure" <|
                \_ ->
                    let
                        g =
                            Game.init 7
                    in
                    ( ( g.position, g.money ), ( Dict.size g.stones, Stone.count Treasure (Dict.values g.stones) ) )
                        |> Expect.equal ( ( 0, 300 ), ( List.length (Map.stoneSlots g.map), 1 ) )
            , test "coins lie exactly on the coin slots" <|
                \_ ->
                    let
                        g =
                            Game.init 3
                    in
                    Dict.keys g.stones |> Expect.equal (Map.stoneSlots g.map)
            , test "init is deterministic" <|
                \_ ->
                    (Game.init 11).stones |> Expect.equal (Game.init 11).stones
            , test "initAt 2 is init" <|
                \_ -> List.map (Game.initAt 2) [ 1, 2, 3 ] |> Expect.equal (List.map Game.init [ 1, 2, 3 ])
            , test "at every scale: a coin on every slot, one treasure, and every valuable kind" <|
                \_ ->
                    List.range 2 6
                        |> List.concatMap (\half -> List.map (\s -> ( half, s )) (List.range 1 10))
                        |> List.filter
                            (\( half, s ) ->
                                let
                                    g =
                                        Game.initAt half s

                                    coins =
                                        Dict.values g.stones
                                in
                                Dict.keys g.stones
                                    /= Map.stoneSlots g.map
                                    || List.any (\kind -> Stone.count kind coins < 1) [ Ruby, Emerald, Topaz, Pirates, TreasureMap ]
                                    || Stone.count Treasure coins
                                    /= 1
                            )
                        |> Expect.equal []
            , test "short random playthroughs at every scale keep the invariants" <|
                \_ ->
                    List.range 2 6
                        |> List.concatMap (\half -> List.concatMap (playthroughFrom (Game.initAt half)) (List.range 1 4))
                        |> Expect.equal []
            , test "money is shown in euros" <|
                \_ -> Game.formatMoney 300 |> Expect.equal "300 €"
            ]
        , describe "walks"
            [ test "a throw offers every position within the roll, each with one shortest simple path" <|
                \_ ->
                    List.range 1 30
                        |> List.map (\seed -> Game.applyMove Throw (Game.init seed))
                        |> List.all
                            (\g ->
                                let
                                    roll =
                                        Maybe.withDefault 0 g.lastRoll

                                    dests =
                                        Game.destinations g

                                    -- every node within `roll` steps over land and sea routes
                                    within =
                                        List.foldl
                                            (\_ ( seen, frontier ) ->
                                                let
                                                    next =
                                                        frontier
                                                            |> List.concatMap (\n -> Map.neighbours Land n g.map ++ Map.neighbours Sea n g.map)
                                                            |> List.filter (\n -> not (List.member n seen))
                                                            |> unique
                                                in
                                                ( seen ++ next, next )
                                            )
                                            ( [ g.position ], [ g.position ] )
                                            (List.range 1 roll)
                                            |> Tuple.first
                                            |> List.filter ((/=) g.position)
                                in
                                (List.sort dests == List.sort within)
                                    && List.all
                                        (\d ->
                                            let
                                                path =
                                                    pathTo g d
                                            in
                                            (List.length path >= 2)
                                                && (List.length path <= roll + 1)
                                                && (List.head path == Just g.position)
                                                && ((List.reverse path |> List.head) == Just d)
                                                && (List.length path == List.length (unique path))
                                        )
                                        dests
                            )
                        |> Expect.equal True
            , test "a walk goes to the tapped destination, within the roll" <|
                \_ ->
                    List.range 1 40
                        |> List.map (Game.init >> throwAndWalk)
                        |> List.filter (\( roll, taken, _ ) -> taken < 1 || taken > roll)
                        |> List.map (\( roll, taken, _ ) -> ( roll, taken ))
                        |> Expect.equal []
            , test "a roll of 4 offers positions 1, 2, 3 and 4 steps away" <|
                \_ ->
                    case
                        List.range 1 60
                            |> List.map (\seed -> Game.applyMove Throw (Game.init seed))
                            |> List.filter (\g -> g.lastRoll == Just 4)
                            |> List.head
                    of
                        Just g ->
                            Game.destinations g
                                |> List.map (\d -> List.length (pathTo g d) - 1)
                                |> unique
                                |> List.sort
                                |> Expect.equal [ 1, 2, 3, 4 ]

                        Nothing ->
                            Expect.fail "no throw of 4 found"
            , test "the die always shows 1..6" <|
                \_ ->
                    List.range 1 200
                        |> List.map (\s -> Tuple.first (Game.rollDie (Game.init s)))
                        |> List.all (\v -> v >= 1 && v <= 6)
                        |> Expect.equal True
            , test "walking to a destination ends there and ends the turn" <|
                \_ ->
                    case pathPair of
                        Just ( g, ( from, to ) ) ->
                            let
                                after =
                                    Game.applyMove (WalkTo to) (walking 1 { g | position = from })
                            in
                            ( after.position, after.phase, after.turn ) |> Expect.equal ( to, Planning, g.turn + 1 )

                        Nothing ->
                            Expect.fail "no adjacent path dots found"
            , test "a walk cannot be stopped early or steered on the way" <|
                \_ ->
                    let
                        g =
                            Game.applyMove Throw (Game.init 5)
                    in
                    Game.moveOptions g
                        |> List.all
                            (\m ->
                                case m of
                                    WalkTo _ ->
                                        True

                                    _ ->
                                        False
                            )
                        |> Expect.equal True
            , test "a walk passes through a named place without stopping or turning its coin" <|
                \_ ->
                    let
                        through g =
                            Game.destinations g
                                |> List.filterMap
                                    (\d ->
                                        let
                                            inner =
                                                pathTo g d |> List.drop 1 |> List.reverse |> List.drop 1
                                        in
                                        List.filter (isStopId g) inner |> List.head |> Maybe.map (\place -> ( d, place ))
                                    )
                                |> List.head
                                |> Maybe.map (\found -> ( g, found ))
                    in
                    case List.filterMap through walksOfFour |> List.head of
                        Just ( g, ( dest, place ) ) ->
                            let
                                after =
                                    Game.applyMove (WalkTo dest) g
                            in
                            ( ( after.position, after.phase ), ( Dict.member place after.stones || not (Dict.member place g.stones), Dict.member place after.turned ) )
                                |> Expect.equal ( ( dest, Planning ), ( True, False ) )

                        Nothing ->
                            Expect.fail "no walk through a named place found"
            , test "from a port, a 4-step destination is walked in 4 steps, through a named place" <|
                \_ ->
                    case
                        walksOfFour
                            |> List.filterMap
                                (\g ->
                                    Game.destinations g
                                        |> List.filter (\d -> List.length (pathTo g d) == 5 && List.any (isStopId g) (pathTo g d |> List.drop 1 |> List.take 3))
                                        |> List.head
                                        |> Maybe.map (Tuple.pair g)
                                )
                            |> List.head
                    of
                        Just ( g, dest ) ->
                            let
                                after =
                                    Game.applyMove (WalkTo dest) g
                            in
                            ( List.length (pathTo g dest) - 1, after.position, after.phase ) |> Expect.equal ( 4, dest, Planning )

                        Nothing ->
                            Expect.fail "no 4-walk through a named place found"
            , test "paths branch at named places: several destinations share a path up to one" <|
                \_ ->
                    let
                        branchesAtPlace g =
                            let
                                paths =
                                    List.map (pathTo g) (Game.destinations g)

                                commonPrefix a b =
                                    List.map2 Tuple.pair a b |> takeWhile (\( x, y ) -> x == y) |> List.map Tuple.first
                            in
                            List.any
                                (\a ->
                                    List.any
                                        (\b ->
                                            a
                                                /= b
                                                && (case List.reverse (commonPrefix a b) of
                                                        last :: _ :: _ ->
                                                            isStopId g last

                                                        _ ->
                                                            False
                                                   )
                                        )
                                        paths
                                )
                                paths
                    in
                    List.any branchesAtPlace walksOfFour |> Expect.equal True
            , test "only the end coin of a walk is turned, exactly once" <|
                \_ ->
                    List.range 1 20
                        |> List.map (Game.init >> throwAndWalk)
                        |> List.all
                            (\( _, _, after ) ->
                                -- one coin, the end one; none if the walk ends on a start
                                -- or on a route dot (dots hold no coin)
                                Dict.keys after.turned
                                    == (if List.member after.position [ 0, 1 ] || not (isStopId after after.position) then
                                            []

                                        else
                                            [ after.position ]
                                       )
                            )
                        |> Expect.equal True
            , test "final arrival on the swamp applies coin and trap once" <|
                \_ ->
                    case
                        findNode
                            (\g n ->
                                n.kind == Special Swamp && not (List.isEmpty (Map.neighbours Land n.id g.map))
                            )
                    of
                        Just ( g, swamp ) ->
                            let
                                from =
                                    Map.neighbours Land swamp.id g.map |> List.head |> Maybe.withDefault -1

                                after =
                                    walking 1 { g | position = from, stones = Dict.singleton swamp.id Topaz, money = 0 }
                                        |> Game.applyMove (WalkTo swamp.id)
                            in
                            ( ( after.money, after.trap, after.turn ), Game.moveOptions after )
                                |> Expect.equal ( ( 300, Just Game.InSwamp, g.turn + 1 ), [ RollToEscape ] )

                        Nothing ->
                            Expect.fail "no swamp found"
            , test "illegal moves are rejected" <|
                \_ -> Game.tryMove (WalkTo 3) (Game.init 1) |> Expect.err
            ]
        , describe "movement costs"
            [ test "a walk leaving a port by sea costs 100" <|
                \_ ->
                    case seaPort of
                        Just ( g, n ) ->
                            let
                                seaStep =
                                    Map.neighbours Sea n.id g.map |> List.head |> Maybe.withDefault -1

                                after =
                                    Game.applyMove (WalkTo seaStep) (walking 1 { g | stones = Dict.empty })
                            in
                            ( after.money, after.position ) |> Expect.equal ( 200, seaStep )

                        Nothing ->
                            Expect.fail "no sea port found"
            , test "land walks are free" <|
                \_ ->
                    case pathPair of
                        Just ( g, ( from, to ) ) ->
                            (Game.applyMove (WalkTo to) (walking 1 { g | position = from, stones = Dict.empty })).money
                                |> Expect.equal 300

                        Nothing ->
                            Expect.fail "no adjacent path dots found"
            , test "with less than 100 at a port: no sea paths, but a free sail of up to 2 steps" <|
                \_ ->
                    case seaPort of
                        Just ( g, n ) ->
                            let
                                poor =
                                    { g | money = 50, stones = Dict.empty }

                                sea =
                                    Map.neighbours Sea n.id g.map

                                thrown =
                                    walking 6 poor

                                sailing =
                                    Game.applyMove SailFree poor

                                lengths =
                                    List.map (\d -> List.length (pathTo sailing d) - 1) (Game.destinations sailing)

                                oneStep =
                                    Game.destinations sailing |> List.filter (\d -> List.length (pathTo sailing d) == 2) |> List.head |> Maybe.withDefault -1
                            in
                            Expect.all
                                [ \_ -> List.member SailFree (Game.moveOptions poor) |> Expect.equal True
                                , \_ ->
                                    Game.destinations thrown
                                        |> List.any (\d -> List.member (pathTo thrown d |> List.drop 1 |> List.head |> Maybe.withDefault -1) sea)
                                        |> Expect.equal False
                                , \_ -> ( List.member 1 lengths, List.all (\l -> l == 1 || l == 2) lengths ) |> Expect.equal ( True, True )
                                , \_ ->
                                    let
                                        after =
                                            Game.applyMove (WalkTo oneStep) sailing
                                    in
                                    ( after.position, after.phase, after.money ) |> Expect.equal ( oneStep, Planning, 50 )
                                ]
                                ()

                        Nothing ->
                            Expect.fail "no sea port found"
            , test "flying costs 500 and moves directly" <|
                \_ ->
                    case airPort of
                        Just ( g, n ) ->
                            let
                                target =
                                    airTarget g n.id

                                after =
                                    Game.applyMove (Fly target) { g | stones = Dict.empty, money = 500 }
                            in
                            ( after.money, after.position ) |> Expect.equal ( 0, target )

                        Nothing ->
                            Expect.fail "no air port found"
            , test "cannot fly with less than 500" <|
                \_ ->
                    case airPort of
                        Just ( g, n ) ->
                            Game.tryMove (Fly (airTarget g n.id)) { g | money = 499 } |> Expect.err

                        Nothing ->
                            Expect.fail "no air port found"
            ]
        , describe "coins"
            [ test "ruby gives 1000" <|
                \_ -> (Game.revealStone (withStone plainPortId Ruby (Game.init 2))).money |> Expect.equal 1300
            , test "emerald gives 500, double at Cartagena" <|
                \_ ->
                    ( (Game.revealStone (withStone plainPortId Emerald (Game.init 2))).money
                    , (Game.revealStone (withStone treasurePortId Emerald (Game.init 2))).money
                    )
                        |> Expect.equal ( 800, 1300 )
            , test "pirates take all money" <|
                \_ -> (Game.revealStone (withStone plainPortId Pirates (Game.init 2))).money |> Expect.equal 0
            , test "the treasure is carried" <|
                \_ -> (Game.revealStone (withStone plainPortId Treasure (Game.init 2))).hasTreasure |> Expect.equal True
            , test "blank at the hurricane coast skips 3 turns" <|
                \_ ->
                    let
                        after =
                            Game.revealStone (withStone hurricaneId Blank (Game.init 2))
                    in
                    ( after.skipTurns, Game.moveOptions after ) |> Expect.equal ( 3, [ EndTurn ] )
            , test "plain blank does nothing" <|
                \_ ->
                    let
                        after =
                            Game.revealStone (withStone plainPortId Blank (Game.init 2))
                    in
                    ( after.money, after.skipTurns ) |> Expect.equal ( 300, 0 )
            , test "a treasure map leaves the treasure face-down on the board" <|
                \_ ->
                    let
                        g =
                            Game.init 2

                        setup =
                            { g | position = plainPortId, stones = Dict.fromList [ ( plainPortId, TreasureMap ), ( 9, Ruby ), ( 12, Treasure ) ] }
                    in
                    (Game.revealStone setup).stones
                        |> Dict.get 12
                        |> Expect.equal (Just Treasure)
            ]
        , describe "winning"
            [ test "arriving at the cove with the treasure wins" <|
                \_ ->
                    let
                        g =
                            Game.init 4

                        from =
                            Map.neighbours Land coveId g.map ++ Map.neighbours Sea coveId g.map |> List.head |> Maybe.withDefault -1

                        after =
                            Game.applyMove (WalkTo coveId) (walking 1 { g | position = from, hasTreasure = True })
                    in
                    ( Game.isWon after, Game.isGameOver after, Game.moveOptions after ) |> Expect.equal ( True, True, [] )
            , test "walking into a goal port with the treasure wins at once, even with steps left" <|
                \_ ->
                    let
                        g =
                            Game.init 4

                        from =
                            Map.neighbours Land coveId g.map ++ Map.neighbours Sea coveId g.map |> List.head |> Maybe.withDefault -1

                        thrown =
                            walking 5 { g | position = from, hasTreasure = True }

                        after =
                            Game.applyMove (WalkTo coveId) thrown
                    in
                    ( List.member coveId (Game.destinations thrown), Game.isWon after, after.position ) |> Expect.equal ( True, True, coveId )
            , test "arriving without the treasure does not win" <|
                \_ ->
                    let
                        g =
                            Game.init 4

                        from =
                            Map.neighbours Land coveId g.map ++ Map.neighbours Sea coveId g.map |> List.head |> Maybe.withDefault -1
                    in
                    Game.isWon (Game.applyMove (WalkTo coveId) (walking 1 { g | position = from })) |> Expect.equal False
            , test "exceeding the turn limit loses" <|
                \_ ->
                    let
                        g =
                            Game.init 4
                    in
                    Game.isLost (Game.applyMove EndTurn { g | turn = Game.maxTurns }) |> Expect.equal True
            ]
        , test "optionsFor caches non-empty sailTargets when broke at a port with both land and sea routes" <|
            \_ ->
                case seaPort of
                    Just ( g, n ) ->
                        let
                            poor =
                                { g | money = 0, stones = Dict.empty }

                            opts =
                                Game.optionsFor poor
                        in
                        ( List.member Throw opts.moves
                        , List.member SailFree opts.moves
                        , not (List.isEmpty opts.sailTargets) && List.all (\d -> List.member d (Game.destinations (Game.applyMove SailFree poor))) opts.sailTargets
                        )
                            |> Expect.equal ( True, True, True )

                    Nothing ->
                        Expect.fail "no sea port found"
        , test "random playthroughs keep invariants" <|
            \_ ->
                List.range 1 15 |> List.concatMap playthrough |> Expect.equal []
        ]
