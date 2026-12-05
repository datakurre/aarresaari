module Map exposing
    ( Edge
    , Kind(..)
    , Landmass
    , Map
    , Node
    , SpecialPlace(..)
    , Transport(..)
    , generate
    , generateAt
    , getNode
    , height
    , homeId
    , isConnected
    , flightStops
    , isStop
    , neighbours
    , nodeList
    , nodeName
    , reachableFrom
    , startIds
    , stoneSlots
    , stopCount
    , stopCountAt
    , width
    )

{-| Procedurally generated Caribbean treasure map.

The board is a set of islands (landmasses). Ports on the same island are
joined by land routes (dotted paths); islands are joined by sea routes
(paid, but sea legs have fewer dots per distance, so ships are faster), and a
handful of long-distance air routes ("ilmapallo", a hot-air balloon) join ports
directly.


## Theme mapping (Afrikan tähti -> Aarrekartta, Caribbean)

  - Tangier (start) -> **Tortuga**, the pirate haven where the game starts.
    `Start` node, id 0.
  - Cairo (second start / return point) -> **Merirosvojen poukama**
    (the pirates' cove). `Start` node, id 1. The treasure (Aarressaaren aarre, the Star of the original) may be returned to
    either Tortuga or the cove.
  - Cape Town (first arrival +500) -> **Port Royal** (`Special Bounty`):
    the governor pays a privateer's bounty on the first visit.
  - Gold Coast (gems pay double) -> **Cartagena** (`Special TreasurePort`):
    the Spanish treasure port, gems found there are worth double.
  - Slave Coast (blank = skip 3 turns) -> **Hurrikaaniranta**
    (`Special HurricaneCoast`): an empty stone there means a hurricane, sit
    out 3 turns. Renamed to avoid the slavery theme.
  - St. Helena (leave only on 1-2) -> **Autiosaari** (`Island`): a lone
    islet reachable only by sea/air; arriving there maroons you.
  - Sahara (Bedouins, freed on 1-2) -> **Mangrovesuo** (`Special Swamp`):
    swamp dots on some land routes; stepping on one ends the move and you are
    stuck until you roll 1 or 2.
  - Red dots -> ports named after real Caribbean towns, grouped by island
    (Kuuba, Jamaika, Hispaniola, Puerto Rico, Bahama, ...). Island and port
    names are flavour only; geography is random.


## Generation

  - 23 stops (30% fewer than the first version's 33): 2 starts, Port Royal,
    17 plain red dots, Cartagena,
    Hurrikaaniranta and Autiosaari. Every node except the two starts holds a
    face-down coin (`stoneSlots`).
  - Stops are placed on a jittered 8x5 grid (guaranteed spacing), clustered
    into islands (nearest of 4 random island seeds), and pulled a little
    towards their island centroid to open up sea between islands. An island's
    long side is squeezed so its drawn box is at most 2:1 (`islandAspectCap`).
  - Land routes: a minimum spanning tree inside each island, plus a few extra
    non-crossing land routes. Sea routes: a minimum spanning tree over the
    islands (closest port pairs), plus a few extras. This makes the map
    connected by construction. Air routes: up to 5 long links, each with one dot in
    the middle that the balloon passes over.
  - Each land/sea route gets 1-3 intermediate dots (waypoints) depending on
    length, so no two stops are ever next to each other; a swamp route gets
    three, with the swamp in the middle. Route dots hold no coin. Node count is typically 44-50 (it was 74-79 before the route-dot and town
    cuts), so about 42-47 coins.

Coordinates are in a 0..1000 x 0..700 space.


## Map scale

`generateAt` takes a map scale in half-steps (2 = 1x, 3 = 1.5x, 4 = 2x,
5 = 2.5x, 6 = 3x). A larger scale draws bigger pieces on the same 1000x700
board, so the map has fewer stops, fewer routes and fewer dots per route
(the die counts every dot), see `densityFor`. Scale 1 (`generate`) is the map
described above, unchanged.

-}

import Array exposing (Array)
import Dict exposing (Dict)
import Random
import Set exposing (Set)



-- TYPES


{-| How a route is travelled.
-}
type Transport
    = Land
    | Sea
    | Air


{-| Special places adapted from Afrikan tähti, see the module docs.
-}
type SpecialPlace
    = Bounty
    | TreasurePort
    | HurricaneCoast
    | Swamp


{-| What a node is.

  - `Start`: Tortuga / pirates' cove; Aarressaaren aarre must be brought back here.
  - `RedDot`: a port with a hidden stone.
  - `LandPath`: a dot on a land route.
  - `SeaPath`: a dot on a sea route.
  - `Island`: the marooning islet (red dot with a stone).
  - `Special`: see `SpecialPlace`. Bounty/TreasurePort/HurricaneCoast are
    ports; Swamp is a dot on a land route.

-}
type Kind
    = Start
    | RedDot
    | LandPath
    | SeaPath
    | Island
    | Special SpecialPlace


{-| A place on the map. `landmass` is the island the node lies on (`Nothing`
for dots out at sea).
-}
type alias Node =
    { id : Int
    , name : String
    , kind : Kind
    , x : Float
    , y : Float
    , landmass : Maybe Int
    }


{-| An undirected route segment between two neighbouring nodes.
-}
type alias Edge =
    { from : Int
    , to : Int
    , transport : Transport
    }


{-| An island, for drawing coastlines around its nodes.
-}
type alias Landmass =
    { id : Int
    , name : String
    , nodeIds : List Int
    }


{-| The whole map.
-}
type alias Map =
    { nodes : Dict Int Node
    , edges : List Edge
    , landmasses : List Landmass
    , scale : Float
    }



-- CONSTANTS


{-| Width of the coordinate space.
-}
width : Float
width =
    1000


{-| Height of the coordinate space.
-}
height : Float
height =
    700


{-| Number of stop nodes (ports, starts, specials) at map scale 1.
-}
stopCount : Int
stopCount =
    stopCountAt 2


{-| Number of stop nodes at a map scale in half-steps (see `generateAt`).
-}
stopCountAt : Int -> Int
stopCountAt half =
    (densityFor half).stops


{-| How dense a map is at one map scale. `k` is the scale (1 to 3): lengths
tied to the drawn size of the pieces (dot spacing, clearances, island
padding, wiggle) grow with it.
-}
type alias Density =
    { half : Int
    , k : Float
    , cols : Int
    , rows : Int
    , stops : Int
    , islands : Int
    , extraLand : Int
    , extraSea : Int
    , air : Int
    , swamps : Int
    , maxDots : Int
    , jitter : Float
    }


{-| The density for a map scale in half-steps 2..6, 2 being scale 1 (any other
value is scale 1).
-}
densityFor : Int -> Density
densityFor halfSteps =
    let
        half =
            if halfSteps >= 2 && halfSteps <= 6 then
                halfSteps

            else
                2

        d k cols rows stops islands extraLand extraSea air swamps maxDots jitter =
            { half = half, k = k, cols = cols, rows = rows, stops = stops, islands = islands, extraLand = extraLand, extraSea = extraSea, air = air, swamps = swamps, maxDots = maxDots, jitter = jitter }
    in
    case half of
        3 ->
            d 1.5 6 4 15 3 2 3 3 2 2 0.22

        4 ->
            d 2 5 3 11 3 1 2 2 1 2 0.16

        5 ->
            d 2.5 4 3 9 2 1 1 1 1 1 0.12

        6 ->
            d 3 4 2 8 2 0 1 1 0 1 0.1

        _ ->
            d 1 8 5 23 4 3 4 5 2 3 0.28


{-| How far stops stay from their island centroid (1 = not pulled in). With
fewer islands (4, was 7) the islands are spread wider (was 0.72) so they fill
the sea the removed islands left.
-}
islandSpread : Float
islandSpread =
    0.95


{-| Longest-to-shortest side cap of an island's drawn bounding box (its
stops plus `islandPadding`), so no island becomes a stretched sliver. Route
dots wiggle a little, so the drawn islands stay within about 2.2:1.
-}
islandAspectCap : Float
islandAspectCap =
    2


{-| Drawing units the sand shoreline adds around an island's stops (both sides
together).
-}
islandPadding : Float
islandPadding =
    78



-- QUERIES


{-| Look up a node.
-}
getNode : Int -> Map -> Maybe Node
getNode id map =
    Dict.get id map.nodes


{-| Name of a node, or an empty string.
-}
nodeName : Int -> Map -> String
nodeName id map =
    getNode id map |> Maybe.map .name |> Maybe.withDefault ""


{-| All nodes ordered by id.
-}
nodeList : Map -> List Node
nodeList map =
    Dict.values map.nodes


{-| Neighbours of a node along routes of the given transport.
-}
neighbours : Transport -> Int -> Map -> List Int
neighbours transport id map =
    List.filterMap
        (\e ->
            if e.transport /= transport then
                Nothing

            else if e.from == id then
                Just e.to

            else if e.to == id then
                Just e.from

            else
                Nothing
        )
        map.edges


{-| The stops one balloon flight from a stop reaches. An air route is a chain
of dots between two stops, so each air link is followed through its dots to
the stop at its far end.
-}
flightStops : Int -> Map -> List Int
flightStops from map =
    neighbours Air from map
        |> List.filterMap (\first -> followAir from first map)


followAir : Int -> Int -> Map -> Maybe Int
followAir prev cur map =
    case getNode cur map of
        Just n ->
            if isStop n.kind then
                Just cur

            else
                neighbours Air cur map
                    |> List.filter (\next -> next /= prev)
                    |> List.head
                    |> Maybe.andThen (\next -> followAir cur next map)

        Nothing ->
            Nothing


{-| Does movement end when entering a node of this kind? (red dots and every
named place; also the swamp.)
-}
isStop : Kind -> Bool
isStop kind =
    case kind of
        LandPath ->
            False

        SeaPath ->
            False

        _ ->
            True


{-| Ids of the nodes that hold a coin at setup, ascending: every node except
the two starts (path dots included).
-}
stoneSlots : Map -> List Int
stoneSlots map =
    nodeList map |> List.filter (\n -> n.kind /= Start && isStop n.kind) |> List.map .id


{-| Ids of the start nodes (Tortuga first).
-}
startIds : Map -> List Int
startIds map =
    nodeList map |> List.filter (\n -> n.kind == Start) |> List.map .id


{-| The node where the explorer starts (Tortuga).
-}
homeId : Int
homeId =
    0


{-| All nodes reachable from a node using any transport.
-}
reachableFrom : Int -> Map -> Set Int
reachableFrom start map =
    let
        adjacency =
            List.foldl
                (\e acc ->
                    acc
                        |> Dict.update e.from (\m -> Just (e.to :: Maybe.withDefault [] m))
                        |> Dict.update e.to (\m -> Just (e.from :: Maybe.withDefault [] m))
                )
                Dict.empty
                map.edges

        go frontier seen =
            case frontier of
                [] ->
                    seen

                n :: rest ->
                    let
                        next =
                            Dict.get n adjacency
                                |> Maybe.withDefault []
                                |> List.filter (\m -> not (Set.member m seen))
                    in
                    go (next ++ rest) (List.foldl Set.insert seen next)
    in
    go [ start ] (Set.singleton start)


{-| Is every node reachable from every other node?
-}
isConnected : Map -> Bool
isConnected map =
    case Dict.keys map.nodes of
        [] ->
            True

        first :: _ ->
            Set.size (reachableFrom first map) == Dict.size map.nodes



-- GENERATION


type alias Point =
    { x : Float, y : Float }


type alias Route =
    { a : Int
    , b : Int
    , transport : Transport
    }


{-| Generate a map deterministically from a seed, at map scale 1.
-}
generate : Int -> Map
generate =
    generateAt 2


{-| Generate a map deterministically from a map scale in half-steps (2 = 1x,
3 = 1.5x, 4 = 2x, 5 = 2.5x, 6 = 3x; any other value is 1x) and a seed. Above scale 1, a map
whose stops crowd each other (closer than `minStopSpacing`) is drawn again
from a seed derived from the first, up to `spacingRetries` times; if none
fits, the roomiest try is kept. Scale 1 never retries.
-}
generateAt : Int -> Int -> Map
generateAt halfSteps seedValue =
    let
        density =
            densityFor halfSteps

        first =
            generateWith density seedValue
    in
    if density.half == 2 then
        first

    else
        retrySpacing density seedValue 1 first


{-| How many times a crowded map (above scale 1) is drawn again.
-}
spacingRetries : Int
spacingRetries =
    20


{-| The closest two stops may stand at a map scale, in drawing units: their
discs (radius 20k) and the forts above them (70 wide, grown 1 + 0.4(k-1))
keep clear of each other. The grid cells at the larger scales are not much
bigger than this, so it is a little under the cell size.
-}
minStopSpacing : Density -> Float
minStopSpacing density =
    min (100 * density.k) (0.8 * min (width / toFloat density.cols) (height / toFloat density.rows))


retrySpacing : Density -> Int -> Int -> Map -> Map
retrySpacing density seedValue attempt best =
    if closestStops best >= minStopSpacing density || attempt > spacingRetries then
        best

    else
        let
            next =
                generateWith density (modBy 2147483647 (seedValue + attempt * 1000003))
        in
        retrySpacing density
            seedValue
            (attempt + 1)
            (if closestStops next > closestStops best then
                next

             else
                best
            )


{-| The distance between the two closest stops of a map.
-}
closestStops : Map -> Float
closestStops map =
    let
        stops =
            nodeList map |> List.filter (\n -> isStop n.kind) |> List.map (\n -> ( n.id, { x = n.x, y = n.y } ))

        apart ( ia, a ) ( ib, b ) =
            if ia < ib then
                Just (distance a b)

            else
                Nothing
    in
    stops
        |> List.concatMap (\a -> List.filterMap (apart a) stops)
        |> List.minimum
        |> Maybe.withDefault width


generateWith : Density -> Int -> Map
generateWith density seedValue =
    let
        k =
            density.k

        stopCount_ =
            density.stops

        islandCount =
            density.islands

        islandPadding_ =
            islandPadding * k

        -- candidate lengths grow with the grid cell (1 at scale 1)
        cellGrowth =
            sqrt ((width / toFloat density.cols) * (height / toFloat density.rows) / (width / 8 * (height / 5)))

        seed0 =
            Random.initialSeed seedValue

        cells =
            List.range 0 (density.rows - 1)
                |> List.concatMap (\r -> List.map (\c -> ( c, r )) (List.range 0 (density.cols - 1)))

        ( shuffledCells, seed1 ) =
            shuffle cells seed0

        ( rawPoints, seed2 ) =
            jitterCells density (List.take stopCount_ shuffledCells) seed1

        rawArray =
            Array.fromList rawPoints

        -- Island clustering: nearest of a few random seed points.
        ( clusterSeeds, seed3 ) =
            shuffle (List.range 0 (stopCount_ - 1)) seed2
                |> Tuple.mapFirst (List.take islandCount)

        nearestSeed p =
            clusterSeeds
                |> List.indexedMap (\ci si -> ( distance p (pointAt rawArray si), ci ))
                |> List.minimum
                |> Maybe.map Tuple.second
                |> Maybe.withDefault 0

        clusterOf0 =
            Array.map nearestSeed rawArray

        -- Roles in raw point index space.
        indexed =
            List.indexedMap Tuple.pair rawPoints

        argMax f candidates =
            candidates
                |> List.map (\( i, p ) -> ( f p, i ))
                |> List.maximum
                |> Maybe.map Tuple.second
                |> Maybe.withDefault 0

        tortuga =
            argMax (\p -> -(p.x + p.y)) indexed

        cove =
            argMax (\p -> p.x + p.y) (List.filter (\( i, _ ) -> i /= tortuga) indexed)

        portRoyal =
            argMax (\p -> p.y - abs (p.x - width / 2))
                (List.filter (\( i, _ ) -> i /= tortuga && i /= cove) indexed)

        others =
            List.filter (\i -> i /= tortuga && i /= cove && i /= portRoyal) (List.range 0 (stopCount_ - 1))

        ( shuffledOthers, seed4 ) =
            shuffle others seed3

        -- The marooning islet gets its own cluster: prefer a point near the map edge.
        islet =
            shuffledOthers
                |> List.take 6
                |> List.map (\i -> ( edgeDistance (pointAt rawArray i), i ))
                |> List.minimum
                |> Maybe.map Tuple.second
                |> Maybe.withDefault 3

        restOthers =
            List.filter ((/=) islet) shuffledOthers

        treasurePort =
            List.head restOthers |> Maybe.withDefault 4

        hurricane =
            List.head (List.drop 1 restOthers) |> Maybe.withDefault 5

        reds =
            List.drop 2 restOthers

        isletCluster =
            islandCount

        clusterOf =
            Array.set islet isletCluster clusterOf0

        clusterIds =
            Array.toList clusterOf |> Set.fromList |> Set.toList

        membersOf c =
            List.filter (\i -> Array.get i clusterOf == Just c) (List.range 0 (stopCount_ - 1))

        -- Pull points towards their island centroid to open up the sea.
        centroid c =
            let
                ms =
                    List.map (pointAt rawArray) (membersOf c)

                n =
                    toFloat (max 1 (List.length ms))
            in
            { x = List.sum (List.map .x ms) / n, y = List.sum (List.map .y ms) / n }

        centroids =
            Dict.fromList (List.map (\c -> ( c, centroid c )) clusterIds)

        -- Squeeze an island's long side so its drawn shape (stops plus the
        -- sand padding) is at most `islandAspectCap`:1, never a long sliver.
        squeeze c =
            let
                ms =
                    List.map (pointAt rawArray) (membersOf c)

                spanOf f =
                    islandSpread * ((List.maximum (List.map f ms) |> Maybe.withDefault 0) - (List.minimum (List.map f ms) |> Maybe.withDefault 0))

                ( w, h ) =
                    ( spanOf .x, spanOf .y )

                fit long short =
                    if long + islandPadding_ > islandAspectCap * (short + islandPadding_) && long > 0 then
                        max 0 (islandAspectCap * (short + islandPadding_) - islandPadding_) / long

                    else
                        1
            in
            ( fit w h, fit h w )

        squeezes =
            Dict.fromList (List.map (\c -> ( c, squeeze c )) clusterIds)

        points =
            Array.indexedMap
                (\i p ->
                    case Array.get i clusterOf |> Maybe.andThen (\c -> Maybe.map2 Tuple.pair (Dict.get c centroids) (Dict.get c squeezes)) of
                        Just ( ctr, ( fx, fy ) ) ->
                            { x = ctr.x + islandSpread * fx * (p.x - ctr.x), y = ctr.y + islandSpread * fy * (p.y - ctr.y) }

                        Nothing ->
                            p
                )
                rawArray

        dist i j =
            distance (pointAt points i) (pointAt points j)

        -- Land: MST inside each island.
        landTree =
            List.concatMap (\c -> minimumSpanningTree dist (membersOf c)) clusterIds

        -- Sea: MST over islands using closest port pairs.
        closestPair c1 c2 =
            List.concatMap (\i -> List.map (\j -> ( dist i j, i, j )) (membersOf c2)) (membersOf c1)
                |> List.minimum
                |> Maybe.map (\( _, i, j ) -> ( i, j ))

        islandPairs =
            List.concatMap
                (\c1 ->
                    List.filterMap
                        (\c2 ->
                            if c1 < c2 then
                                Just ( c1, c2 )

                            else
                                Nothing
                        )
                        clusterIds
                )
                clusterIds

        islandLinks =
            List.filterMap (\( c1, c2 ) -> closestPair c1 c2 |> Maybe.map (\p -> ( ( c1, c2 ), p ))) islandPairs

        clusterDist ( _, ( i, j ) ) =
            dist i j

        seaTree =
            minimumSpanningTreeBy clusterIds islandLinks clusterDist

        baseRoutes =
            List.map (\( i, j ) -> { a = i, b = j, transport = Land }) landTree
                ++ List.map (\( i, j ) -> { a = i, b = j, transport = Sea }) seaTree

        -- Extra land routes inside islands.
        sameCluster i j =
            Array.get i clusterOf == Array.get j clusterOf

        connected routes i j =
            List.any (\r -> (r.a == i && r.b == j) || (r.a == j && r.b == i)) routes

        landCandidates =
            allPairs stopCount_
                |> List.filter (\( i, j ) -> sameCluster i j && dist i j < 230 * cellGrowth)

        ( shuffledLand, seed5 ) =
            shuffle landCandidates seed4

        withLand =
            addNonCrossing k points Land density.extraLand shuffledLand baseRoutes

        seaCandidates =
            islandLinks
                |> List.map Tuple.second
                |> List.filter (\( i, j ) -> dist i j < 320 * cellGrowth)

        ( shuffledSea, seed6 ) =
            shuffle seaCandidates seed5

        withSea =
            addNonCrossing k points Sea density.extraSea shuffledSea withLand

        -- Air routes: long direct links between ports.
        airCandidates =
            allPairs stopCount_
                |> List.filter (\( i, j ) -> dist i j > 300 && dist i j < 650 && not (connected withSea i j))

        ( shuffledAir, seed7 ) =
            shuffle airCandidates seed6

        airRoutes =
            List.foldl
                (\( i, j ) ( acc, used ) ->
                    if List.length acc >= density.air || Set.member i used || Set.member j used then
                        ( acc, used )

                    else
                        ( { a = i, b = j, transport = Air } :: acc, Set.insert i (Set.insert j used) )
                )
                ( [], Set.empty )
                shuffledAir
                |> Tuple.first
                |> List.reverse

        surfaceRoutes =
            withSea

        -- Swamps: on land routes not touching a start (above scale 1, only
        -- on routes long enough for a swamp route's three dots).
        swampCandidates =
            surfaceRoutes
                |> List.indexedMap Tuple.pair
                |> List.filter
                    (\( _, r ) ->
                        r.transport == Land
                            && not (List.member r.a [ tortuga, cove ])
                            && not (List.member r.b [ tortuga, cove ])
                            && (density.half == 2 || dist r.a r.b >= swampRouteLength k)
                    )
                |> List.map Tuple.first

        ( shuffledSwamps, seed8 ) =
            shuffle swampCandidates seed7

        swampRoutes =
            Set.fromList (List.take density.swamps shuffledSwamps)

        -- Renumber stops: 0 Tortuga, 1 cove, 2 Port Royal, 3 islet, 4 Cartagena, 5 hurricane coast, then ports.
        order =
            [ tortuga, cove, portRoyal, islet, treasurePort, hurricane ] ++ reds

        newId =
            Dict.fromList (List.indexedMap (\n i -> ( i, n )) order)

        idOf i =
            Dict.get i newId |> Maybe.withDefault i

        -- Island names and port names.
        ( shuffledCatalog, seed9 ) =
            shuffle islandCatalog seed8

        realClusters =
            List.filter ((/=) isletCluster) clusterIds

        clusterInfo =
            List.map2 Tuple.pair realClusters (shuffledCatalog ++ List.repeat islandCount ( "Nimetön saari", [] ))
                |> Dict.fromList

        ( shuffledFallback, seed10 ) =
            shuffle fallbackNames seed9

        portNames =
            assignPortNames reds clusterOf clusterInfo shuffledFallback

        stopKind i =
            if i == tortuga || i == cove then
                Start

            else if i == portRoyal then
                Special Bounty

            else if i == islet then
                Island

            else if i == treasurePort then
                Special TreasurePort

            else if i == hurricane then
                Special HurricaneCoast

            else
                RedDot

        stopName i =
            if i == tortuga then
                "Tortuga"

            else if i == cove then
                "Merirosvojen poukama"

            else if i == portRoyal then
                "Port Royal"

            else if i == islet then
                "Autiosaari"

            else if i == treasurePort then
                "Cartagena"

            else if i == hurricane then
                "Hurrikaaniranta"

            else
                Dict.get i portNames |> Maybe.withDefault "Satama"

        landmassIndex =
            Dict.fromList (List.indexedMap (\n c -> ( c, n )) clusterIds)

        landmassOf i =
            Array.get i clusterOf |> Maybe.andThen (\c -> Dict.get c landmassIndex)

        stopNodes =
            List.map
                (\i ->
                    let
                        p =
                            pointAt points i
                    in
                    { id = idOf i, name = stopName i, kind = stopKind i, x = p.x, y = p.y, landmass = landmassOf i }
                )
                (List.range 0 (stopCount_ - 1))

        ( wiggles, _ ) =
            Random.step (Random.list (List.length surfaceRoutes) (Random.list 3 (Random.float -1 1))) seed10

        -- air routes are expanded like the others (no wiggle), so they get dots too
        allRouteSpecs =
            List.map2 Tuple.pair surfaceRoutes wiggles
                ++ List.map (\r -> ( r, [] )) airRoutes

        ( waypointNodes, surfaceEdges, _ ) =
            List.foldl
                (\( routeIndex, ( route, wiggle ) ) ( nodesAcc, edgesAcc, nextId ) ->
                    let
                        ( ns, es ) =
                            expandRoute
                                { route = route
                                , from = pointAt points route.a
                                , to = pointAt points route.b
                                , fromId = idOf route.a
                                , toId = idOf route.b
                                , firstId = nextId
                                , wiggle = wiggle
                                , swamp = Set.member routeIndex swampRoutes
                                , landmass = landmassOf route.a
                                , density = density
                                }
                    in
                    ( nodesAcc ++ ns, edgesAcc ++ es, nextId + List.length ns )
                )
                ( [], [], stopCount_ )
                (List.indexedMap Tuple.pair allRouteSpecs)

        allNodes =
            stopNodes ++ waypointNodes

        landmasses =
            List.map
                (\c ->
                    let
                        lm =
                            Dict.get c landmassIndex |> Maybe.withDefault 0
                    in
                    { id = lm
                    , name =
                        if c == isletCluster then
                            "Autiosaari"

                        else
                            Dict.get c clusterInfo |> Maybe.map Tuple.first |> Maybe.withDefault "Saari"
                    , nodeIds =
                        allNodes |> List.filter (\n -> n.landmass == Just lm) |> List.map .id
                    }
                )
                clusterIds
    in
    { nodes = Dict.fromList (List.map (\n -> ( n.id, n )) allNodes)
    , edges = surfaceEdges
    , landmasses = landmasses
    , scale = k
    }


allPairs : Int -> List ( Int, Int )
allPairs stops =
    List.range 0 (stops - 1)
        |> List.concatMap (\i -> List.map (\j -> ( i, j )) (List.range (i + 1) (stops - 1)))


{-| The shortest land route that may hold a swamp above scale 1: its three
dots and two stops need four gaps of at least 40k (a stop disc, a dot disc
and some clear ground).
-}
swampRouteLength : Float -> Float
swampRouteLength k =
    4 * 40 * k


assignPortNames : List Int -> Array Int -> Dict Int ( String, List String ) -> List String -> Dict Int String
assignPortNames reds clusterOf clusterInfo fallback =
    let
        step i ( names, used, spare ) =
            let
                candidates =
                    Array.get i clusterOf
                        |> Maybe.andThen (\c -> Dict.get c clusterInfo)
                        |> Maybe.map Tuple.second
                        |> Maybe.withDefault []
                        |> List.filter (\n -> not (Set.member n used))
            in
            case candidates of
                n :: _ ->
                    ( Dict.insert i n names, Set.insert n used, spare )

                [] ->
                    case spare of
                        s :: rest ->
                            ( Dict.insert i s names, Set.insert s used, rest )

                        [] ->
                            ( Dict.insert i ("Satama " ++ String.fromInt i) names, used, [] )

        ( result, _, _ ) =
            List.foldl step ( Dict.empty, Set.empty, fallback ) reds
    in
    result


type alias RouteSpec =
    { route : Route
    , from : Point
    , to : Point
    , fromId : Int
    , toId : Int
    , firstId : Int
    , wiggle : List Float
    , swamp : Bool
    , landmass : Maybe Int
    , density : Density
    }


{-| Turn a route between two stops into a chain of waypoint nodes and edges.
Sea legs get fewer dots per distance than land legs (ships are faster). The
dot spacing and the wiggle grow with the map scale, and a route has at most
`density.maxDots` dots (a swamp route always has three).
-}
expandRoute : RouteSpec -> ( List Node, List Edge )
expandRoute spec =
    let
        d =
            distance spec.from spec.to

        k =
            spec.density.k

        -- Every route keeps at least one dot between its two stops, so two
        -- large stops are never next to each other. A swamp route gets
        -- three dots, with the swamp in the middle, so it is never next to a stop.
        dots perDot =
            if spec.swamp then
                3

            else
                clamp 1 spec.density.maxDots (round (d / (perDot * k)))

        count =
            case spec.route.transport of
                Sea ->
                    dots 260

                Air ->
                    -- one dot in the middle: the balloon hops over it
                    1

                _ ->
                    dots 165

        dx =
            spec.to.x - spec.from.x

        dy =
            spec.to.y - spec.from.y

        len =
            max 1 d

        amplitude =
            if spec.route.transport == Sea then
                22 * k

            else
                10 * k

        swampIndex =
            (count + 1) // 2

        waypoint m w =
            let
                t =
                    toFloat m / toFloat (count + 1)

                offset =
                    w * amplitude
            in
            { id = spec.firstId + m - 1
            , name =
                if spec.swamp && m == swampIndex then
                    "Mangrovesuo"

                else if spec.route.transport == Sea then
                    "Avomeri"

                else
                    "Polku"
            , kind =
                if spec.swamp && m == swampIndex then
                    Special Swamp

                else if spec.route.transport == Sea then
                    SeaPath

                else
                    LandPath
            , x = clamp 0 width (spec.from.x + t * dx - dy / len * offset)
            , y = clamp 0 height (spec.from.y + t * dy + dx / len * offset)
            , landmass =
                if spec.route.transport == Land then
                    spec.landmass

                else
                    Nothing
            }

        nodes =
            List.map2 waypoint (List.range 1 count) (spec.wiggle ++ List.repeat count 0)

        chain =
            spec.fromId :: List.map .id nodes ++ [ spec.toId ]

        edges =
            List.map2 (\a b -> { from = a, to = b, transport = spec.route.transport }) chain (List.drop 1 chain)
    in
    ( nodes, edges )


{-| Add up to `limit` extra routes that do not cross existing surface routes
or pass too close to a third stop.
-}
addNonCrossing : Float -> Array Point -> Transport -> Int -> List ( Int, Int ) -> List Route -> List Route
addNonCrossing scaleK points transport limit candidates routes =
    List.foldl
        (\( i, j ) ( acc, added ) ->
            let
                pi =
                    pointAt points i

                pj =
                    pointAt points j

                exists =
                    List.any (\r -> (r.a == i && r.b == j) || (r.a == j && r.b == i)) acc

                crosses =
                    List.any
                        (\r ->
                            not (r.a == i || r.a == j || r.b == i || r.b == j)
                                && segmentsIntersect pi pj (pointAt points r.a) (pointAt points r.b)
                        )
                        acc

                tooClose =
                    List.range 0 (Array.length points - 1)
                        |> List.any (\k -> k /= i && k /= j && pointSegmentDistance (pointAt points k) pi pj < 35 * scaleK)
            in
            if added >= limit || exists || crosses || tooClose then
                ( acc, added )

            else
                ( acc ++ [ { a = i, b = j, transport = transport } ], added + 1 )
        )
        ( routes, 0 )
        candidates
        |> Tuple.first


{-| Prim's minimum spanning tree over the given vertices.
-}
minimumSpanningTree : (Int -> Int -> Float) -> List Int -> List ( Int, Int )
minimumSpanningTree dist vertices =
    let
        grow inTree outside acc =
            if List.isEmpty outside then
                List.reverse acc

            else
                let
                    best =
                        Set.toList inTree
                            |> List.concatMap (\i -> List.map (\j -> ( dist i j, i, j )) outside)
                            |> List.minimum
                in
                case best of
                    Just ( _, i, j ) ->
                        grow (Set.insert j inTree) (List.filter ((/=) j) outside) (( i, j ) :: acc)

                    Nothing ->
                        List.reverse acc
    in
    case vertices of
        [] ->
            []

        first :: rest ->
            grow (Set.singleton first) rest []


{-| Prim's MST over clusters, where candidate links carry their endpoints.
Returns the chosen links' stop pairs.
-}
minimumSpanningTreeBy : List Int -> List ( ( Int, Int ), ( Int, Int ) ) -> (( ( Int, Int ), ( Int, Int ) ) -> Float) -> List ( Int, Int )
minimumSpanningTreeBy clusters links weight =
    let
        grow inTree acc =
            if Set.size inTree >= List.length clusters then
                List.reverse acc

            else
                let
                    best =
                        links
                            |> List.filter
                                (\( ( c1, c2 ), _ ) -> Set.member c1 inTree /= Set.member c2 inTree)
                            |> List.map (\l -> ( weight l, l ))
                            |> List.sortBy Tuple.first
                            |> List.head
                in
                case best of
                    Just ( _, ( ( c1, c2 ), pair ) ) ->
                        grow (Set.insert c1 (Set.insert c2 inTree)) (pair :: acc)

                    Nothing ->
                        List.reverse acc
    in
    case clusters of
        [] ->
            []

        first :: _ ->
            grow (Set.singleton first) []



-- GEOMETRY AND RANDOM HELPERS


pointAt : Array Point -> Int -> Point
pointAt points i =
    Array.get i points |> Maybe.withDefault { x = 0, y = 0 }


distance : Point -> Point -> Float
distance a b =
    sqrt ((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2)


edgeDistance : Point -> Float
edgeDistance p =
    List.minimum [ p.x, width - p.x, p.y, height - p.y ] |> Maybe.withDefault 0


orientation : Point -> Point -> Point -> Float
orientation a b c =
    (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)


segmentsIntersect : Point -> Point -> Point -> Point -> Bool
segmentsIntersect p1 p2 p3 p4 =
    let
        d1 =
            orientation p3 p4 p1

        d2 =
            orientation p3 p4 p2

        d3 =
            orientation p1 p2 p3

        d4 =
            orientation p1 p2 p4
    in
    (d1 * d2 < 0) && (d3 * d4 < 0)


pointSegmentDistance : Point -> Point -> Point -> Float
pointSegmentDistance p a b =
    let
        dx =
            b.x - a.x

        dy =
            b.y - a.y

        lenSq =
            dx * dx + dy * dy

        t =
            if lenSq == 0 then
                0

            else
                clamp 0 1 (((p.x - a.x) * dx + (p.y - a.y) * dy) / lenSq)
    in
    distance p { x = a.x + t * dx, y = a.y + t * dy }


jitterCells : Density -> List ( Int, Int ) -> Random.Seed -> ( List Point, Random.Seed )
jitterCells density cells seed =
    let
        ( offsets, seed1 ) =
            Random.step (Random.list (List.length cells) (Random.pair (Random.float -1 1) (Random.float -1 1))) seed

        cellW =
            width / toFloat density.cols

        cellH =
            height / toFloat density.rows

        toPoint ( c, r ) ( dx, dy ) =
            { x = (toFloat c + 0.5) * cellW + dx * cellW * density.jitter
            , y = (toFloat r + 0.5) * cellH + dy * cellH * density.jitter
            }
    in
    ( List.map2 toPoint cells offsets, seed1 )


shuffle : List a -> Random.Seed -> ( List a, Random.Seed )
shuffle list seed =
    let
        ( keys, seed1 ) =
            Random.step (Random.list (List.length list) (Random.float 0 1)) seed
    in
    ( List.map2 Tuple.pair keys list
        |> List.sortBy Tuple.first
        |> List.map Tuple.second
    , seed1
    )



-- NAMES


islandCatalog : List ( String, List String )
islandCatalog =
    [ ( "Kuuba", [ "Havanna", "Santiago de Cuba", "Matanzas", "Baracoa", "Cienfuegos", "Camagüey", "Holguín" ] )
    , ( "Jamaika", [ "Kingston", "Montego Bay", "Ocho Rios", "Port Antonio", "Negril", "Spanish Town" ] )
    , ( "Hispaniola", [ "Santo Domingo", "Port-au-Prince", "Cap-Haïtien", "Puerto Plata", "Jacmel", "La Romana" ] )
    , ( "Puerto Rico", [ "San Juan", "Ponce", "Mayagüez", "Arecibo", "Fajardo", "Aguadilla" ] )
    , ( "Bahama", [ "Nassau", "Freeport", "Andros", "Eleuthera", "Exuma", "Bimini" ] )
    , ( "Trinidad", [ "Port of Spain", "San Fernando", "Chaguaramas", "Arima", "Scarborough" ] )
    , ( "Barbados", [ "Bridgetown", "Speightstown", "Holetown", "Oistins" ] )
    , ( "Martinique", [ "Fort-de-France", "Saint-Pierre", "Le Marin", "La Trinité" ] )
    , ( "Guadeloupe", [ "Pointe-à-Pitre", "Basse-Terre", "Le Moule", "Deshaies" ] )
    , ( "Curaçao", [ "Willemstad", "Oranjestad", "Kralendijk", "Westpunt" ] )
    ]


fallbackNames : List String
fallbackNames =
    [ "Pääkallolahti"
    , "Rommisaari"
    , "Korppiluoto"
    , "Simpukkaranta"
    , "Hylkysärkkä"
    , "Papukaijaniemi"
    , "Kilpikonnaranta"
    , "Aarrelahti"
    , "Palmuranta"
    , "Majakkaniemi"
    , "Kanuunalahti"
    , "Ankkurisatama"
    , "Koralliriutta"
    , "Hainevä"
    , "Tikarinniemi"
    , "Kuunlaguuni"
    , "Delfiinilahti"
    , "Vanha linnake"
    , "Viidakkokylä"
    , "Sumuluoto"
    , "Rapusaari"
    , "Lokkiniemi"
    , "Kultakaivos"
    , "Mustanlipunlahti"
    , "Kompassiluoto"
    , "Hiekkasärkkä"
    , "Laguuni"
    ]
