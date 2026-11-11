%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% This module implements od_error for 'od_error_plain'.
%%% @end
%%%-------------------------------------------------------------------
-module(od_error_plain).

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
to_json(?ERR_PLAIN(ErrorCtx, NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonNotPrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted)) ->
    NoJsonCodePrintedPrint = json_utils:encode(NoJsonCodePrinted),
    JsonNotPrintedJson = token_type:to_json(JsonNotPrinted),
    JsonValuePrintedJson = support_stage:serialize(provider, JsonValuePrinted),
    JsonJsonPrintedJson = erlang:atom_to_binary(JsonJsonPrinted, utf8),
    JsonCodePrintedJson = token_type:to_json(JsonCodePrinted),
    JsonCodePrintedPrint = token_type:to_printable(JsonCodePrinted),

    #{
        <<"id">> => ?ERR_PLAIN_ID,
        <<"ctx">> => od_error:ctx_to_json(ErrorCtx),
        <<"details">> => #{
            <<"noJsonNotPrinted">> => NoJsonNotPrinted,
            <<"noJsonValuePrinted">> => NoJsonValuePrinted,
            <<"noJsonJsonPrinted">> => NoJsonJsonPrinted,
            <<"noJsonCodePrinted">> => NoJsonCodePrinted,
            <<"jsonNotPrinted">> => JsonNotPrintedJson,
            <<"jsonValuePrinted">> => JsonValuePrintedJson,
            <<"jsonJsonPrinted">> => JsonJsonPrintedJson,
            <<"jsonCodePrinted">> => JsonCodePrintedJson
        },
        <<"description">> => od_error:format_description(
            "Printed: ~ts, ~ts, ~ts, ~w, ~ts, ~ts.",
            [NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrintedPrint, JsonValuePrinted, JsonJsonPrintedJson, JsonCodePrintedPrint]
        )
    }.


-spec from_json(json_utils:json_map()) -> t().
from_json(OdErrorJson = #{<<"id">> := ?ERR_PLAIN_ID}) ->
    ErrorCtxJson = maps:get(<<"ctx">>, OdErrorJson, #{}),
    ErrorCtx = od_error:ctx_from_json(ErrorCtxJson),

    DetailsJson = maps:get(<<"details">>, OdErrorJson),

    NoJsonNotPrinted = maps:get(<<"noJsonNotPrinted">>, DetailsJson),
    NoJsonValuePrinted = maps:get(<<"noJsonValuePrinted">>, DetailsJson),
    NoJsonJsonPrinted = maps:get(<<"noJsonJsonPrinted">>, DetailsJson),
    NoJsonCodePrinted = maps:get(<<"noJsonCodePrinted">>, DetailsJson),
    JsonNotPrintedJson = maps:get(<<"jsonNotPrinted">>, DetailsJson),
    JsonNotPrinted = token_type:from_json(JsonNotPrintedJson),
    JsonValuePrintedJson = maps:get(<<"jsonValuePrinted">>, DetailsJson),
    JsonValuePrinted = support_stage:deserialize(provider, JsonValuePrintedJson),
    JsonJsonPrintedJson = maps:get(<<"jsonJsonPrinted">>, DetailsJson),
    JsonJsonPrinted = erlang:binary_to_existing_atom(JsonJsonPrintedJson, utf8),
    JsonCodePrintedJson = maps:get(<<"jsonCodePrinted">>, DetailsJson),
    JsonCodePrinted = token_type:from_json(JsonCodePrintedJson),

    ?ERR_PLAIN(ErrorCtx, NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonNotPrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted).


-spec to_http_code(t()) -> ?HTTP_400_BAD_REQUEST.
to_http_code(_) ->
    ?HTTP_400_BAD_REQUEST.


-spec to_errno(t()) -> {true, od_error:errno()}.
to_errno(_) ->
    {true, ?EINVAL}.
