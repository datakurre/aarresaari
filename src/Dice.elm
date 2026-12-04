module Dice exposing (Config, faceTurn, pips, view)

{-| A six-sided die drawn as a CSS 3D cube.

Six faces carry the pips of `pips`; opposite faces sum to 7 (1 front, 6 back,
2 top, 5 bottom, 3 right, 4 left). `view` turns the cube so the face `value`
looks at the viewer, adding `throws` extra tumbles so every throw spins to a
new orientation; the CSS transition (see `dice.css`) animates it while
`rolling` is set. The die is only a picture; the page wraps it in its own
drag handle.

-}

import Html exposing (Html, div, span)
import Html.Attributes exposing (attribute, class, style)


type alias Config =
    { value : Int
    , rolling : Bool
    , throws : Int
    }


{-| Pip centres as percentages of the die face, for a face value 1..6.
Values outside 1..6 are clamped.
-}
pips : Int -> List ( Int, Int )
pips value =
    let
        lo =
            25

        mid =
            50

        hi =
            75
    in
    case clamp 1 6 value of
        1 ->
            [ ( mid, mid ) ]

        2 ->
            [ ( lo, lo ), ( hi, hi ) ]

        3 ->
            [ ( lo, lo ), ( mid, mid ), ( hi, hi ) ]

        4 ->
            [ ( lo, lo ), ( hi, lo ), ( lo, hi ), ( hi, hi ) ]

        5 ->
            [ ( lo, lo ), ( hi, lo ), ( mid, mid ), ( lo, hi ), ( hi, hi ) ]

        _ ->
            [ ( lo, lo ), ( hi, lo ), ( lo, mid ), ( hi, mid ), ( lo, hi ), ( hi, hi ) ]


{-| Cube rotation (degrees about X and Y) that shows a face to the viewer.
-}
faceTurn : Int -> ( Int, Int )
faceTurn value =
    case clamp 1 6 value of
        1 ->
            ( 0, 0 )

        2 ->
            ( -90, 0 )

        3 ->
            ( 0, -90 )

        4 ->
            ( 0, 90 )

        5 ->
            ( 90, 0 )

        _ ->
            ( 0, 180 )


view : Config -> Html msg
view config =
    let
        face =
            clamp 1 6 config.value

        ( rx, ry ) =
            faceTurn face

        -- Extra whole turns per throw, so each throw tumbles to a new angle.
        tumbleX =
            rx + 720 * config.throws

        tumbleY =
            ry + 360 * config.throws + 360 * modBy 2 (config.throws * face)

        pip ( x, y ) =
            span
                [ class "die__pip"
                , style "left" (String.fromInt x ++ "%")
                , style "top" (String.fromInt y ++ "%")
                ]
                []

        side n =
            div [ class ("die__face die__face--" ++ String.fromInt n) ] (List.map pip (pips n))
    in
    div
        [ class
            (if config.rolling then
                "die die--rolling"

             else
                "die"
            )
        , attribute "role" "img"
        , attribute "aria-label" ("Noppa: " ++ String.fromInt face)
        ]
        [ div [ class "die__shadow" ] []
        , div
            [ class "die__cube"
            , style "transform"
                -- a fixed tilt first, so three faces show and the cube reads as 3D
                ("rotateX(-18deg) rotateY(24deg) rotateX(" ++ String.fromInt tumbleX ++ "deg) rotateY(" ++ String.fromInt tumbleY ++ "deg)")
            ]
            -- three inner planes through the centre fill the rounded corners,
            -- so the die looks solid from every angle
            (List.map (\axis -> div [ class ("die__core die__core--" ++ axis) ] []) [ "x", "y", "z" ]
                ++ List.map side (List.range 1 6)
            )
        ]
