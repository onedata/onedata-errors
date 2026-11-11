%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% This module implements od_error for 'od_error_print_if_null'.
%%% @end
%%%-------------------------------------------------------------------
-module(od_error_print_if_null).

-behaviour(od_error).

-include("errors.hrl").
-include("http/codes.hrl").


-type t() :: {error, #od_error{type :: ?MODULE}}.

-export_type([t/0]).

%% od_error callbacks
-export([to_json/1, from_json/1, to_http_code/1, to_errno/1]).


%%%===================================================================
%%% od_error callbacks
%%%===================================================================


-spec to_json(t()) -> json_utils:json_map().
to_json(?ERR_PRINT_IF_NULL(ErrorCtx, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted)) ->
    {NoJsonValuePrintedJson, NoJsonValuePrintedPrint} = case NoJsonValuePrinted of
        undefined ->
            {null, <<"nothing">>};
        _ ->
            {NoJsonValuePrinted, NoJsonValuePrinted}
    end,
    {NoJsonJsonPrintedJson, NoJsonJsonPrintedPrint} = case NoJsonJsonPrinted of
        undefined ->
            {null, <<"nothing">>};
        _ ->
            {NoJsonJsonPrinted, NoJsonJsonPrinted}
    end,
    {NoJsonCodePrintedJson, NoJsonCodePrintedPrint} = case NoJsonCodePrinted of
        undefined ->
            {null, <<"nothing">>};
        _ ->
            NoJsonCodePrintedPrintTmp = json_utils:encode(NoJsonCodePrinted),
            {NoJsonCodePrinted, NoJsonCodePrintedPrintTmp}
    end,
    {JsonValuePrintedJson, JsonValuePrintedPrint} = case JsonValuePrinted of
        undefined ->
            {null, <<"nothing">>};
        _ ->
            JsonValuePrintedJsonTmp = support_stage:serialize(provider, JsonValuePrinted),
            {JsonValuePrintedJsonTmp, JsonValuePrinted}
    end,
    {JsonJsonPrintedJson, JsonJsonPrintedPrint} = case JsonJsonPrinted of
        undefined ->
            {null, <<"nothing">>};
        _ ->
            JsonJsonPrintedJsonTmp = erlang:atom_to_binary(JsonJsonPrinted, utf8),
            {JsonJsonPrintedJsonTmp, JsonJsonPrintedJsonTmp}
    end,
    {JsonCodePrintedJson, JsonCodePrintedPrint} = case JsonCodePrinted of
        undefined ->
            {null, <<"nothing">>};
        _ ->
            JsonCodePrintedJsonTmp = token_type:to_json(JsonCodePrinted),
            JsonCodePrintedPrintTmp = token_type:to_printable(JsonCodePrinted),
            {JsonCodePrintedJsonTmp, JsonCodePrintedPrintTmp}
    end,

    #{
        <<"id">> => ?ERR_PRINT_IF_NULL_ID,
        <<"ctx">> => od_error:ctx_to_json(ErrorCtx),
        <<"details">> => #{
            <<"noJsonValuePrinted">> => NoJsonValuePrintedJson,
            <<"noJsonJsonPrinted">> => NoJsonJsonPrintedJson,
            <<"noJsonCodePrinted">> => NoJsonCodePrintedJson,
            <<"jsonValuePrinted">> => JsonValuePrintedJson,
            <<"jsonJsonPrinted">> => JsonJsonPrintedJson,
            <<"jsonCodePrinted">> => JsonCodePrintedJson
        },
        <<"description">> => od_error:format_description(
            "Printed: ~ts, ~ts, ~ts, ~w, ~ts, ~ts.",
            [NoJsonValuePrintedPrint, NoJsonJsonPrintedPrint, NoJsonCodePrintedPrint, JsonValuePrintedPrint, JsonJsonPrintedPrint, JsonCodePrintedPrint]
        )
    }.


-spec from_json(json_utils:json_map()) -> t().
from_json(OdErrorJson = #{<<"id">> := ?ERR_PRINT_IF_NULL_ID}) ->
    ErrorCtxJson = maps:get(<<"ctx">>, OdErrorJson, #{}),
    ErrorCtx = od_error:ctx_from_json(ErrorCtxJson),

    DetailsJson = maps:get(<<"details">>, OdErrorJson, #{}),

    NoJsonValuePrinted = utils:null_to_undefined(maps:get(<<"noJsonValuePrinted">>, DetailsJson, null)),
    NoJsonJsonPrinted = utils:null_to_undefined(maps:get(<<"noJsonJsonPrinted">>, DetailsJson, null)),
    NoJsonCodePrinted = utils:null_to_undefined(maps:get(<<"noJsonCodePrinted">>, DetailsJson, null)),
    JsonValuePrinted = case maps:get(<<"jsonValuePrinted">>, DetailsJson, null) of
        null ->
            undefined;
        JsonValuePrintedJson ->
            support_stage:deserialize(provider, JsonValuePrintedJson)
    end,
    JsonJsonPrinted = case maps:get(<<"jsonJsonPrinted">>, DetailsJson, null) of
        null ->
            undefined;
        JsonJsonPrintedJson ->
            erlang:binary_to_existing_atom(JsonJsonPrintedJson, utf8)
    end,
    JsonCodePrinted = case maps:get(<<"jsonCodePrinted">>, DetailsJson, null) of
        null ->
            undefined;
        JsonCodePrintedJson ->
            token_type:from_json(JsonCodePrintedJson)
    end,

    ?ERR_PRINT_IF_NULL(ErrorCtx, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted).


-spec to_http_code(t()) -> ?HTTP_400_BAD_REQUEST.
to_http_code(_) ->
    ?HTTP_400_BAD_REQUEST.


-spec to_errno(t()) -> {true, od_error:errno()}.
to_errno(_) ->
    {true, ?EINVAL}.
