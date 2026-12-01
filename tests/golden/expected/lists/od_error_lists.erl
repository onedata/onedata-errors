%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% This module implements od_error for 'od_error_lists'.
%%% @end
%%%-------------------------------------------------------------------
-module(od_error_lists).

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
to_json(?ERR_LISTS(ErrorCtx, NoCode, CallCode, FunCode, NullableCallCode)) ->
    NoCodePrint = od_error:format_csv(NoCode),
    CallCodeJson = lists:map(fun automation:store_type_to_json/1, CallCode),
    CallCodePrint = od_error:format_csv(CallCodeJson),
    FunCodeJson = lists:map(fun(Element) ->
        case Element of
            default -> <<"system defaults">>;
            _ -> element(2, {ok, _} = ip_utils:to_binary(Element))
        end
    end, FunCode),
    FunCodePrint = od_error:format_csv(FunCodeJson),
    {NullableCallCodeJson, NullableCallCodePrint} = case NullableCallCode of
        undefined ->
            {null, null};
        _ ->
            NullableCallCodeJsonTmp = lists:map(fun atm_task_argument_value_builder:type_to_json/1, NullableCallCode),
            NullableCallCodePrintTmp = od_error:format_csv(NullableCallCodeJsonTmp),
            {NullableCallCodeJsonTmp, NullableCallCodePrintTmp}
    end,

    #{
        <<"id">> => ?ERR_LISTS_ID,
        <<"ctx">> => od_error:ctx_to_json(ErrorCtx),
        <<"details">> => #{
            <<"noCode">> => NoCode,
            <<"callCode">> => CallCodeJson,
            <<"funCode">> => FunCodeJson,
            <<"nullableCallCode">> => NullableCallCodeJson
        },
        <<"description">> => od_error:format_description(
            "Lists: ~ts, ~ts, ~ts, ~ts.",
            [NoCodePrint, CallCodePrint, FunCodePrint, NullableCallCodePrint]
        )
    }.


-spec from_json(json_utils:json_map()) -> t().
from_json(OdErrorJson = #{<<"id">> := ?ERR_LISTS_ID}) ->
    ErrorCtxJson = maps:get(<<"ctx">>, OdErrorJson, #{}),
    ErrorCtx = od_error:ctx_from_json(ErrorCtxJson),

    DetailsJson = maps:get(<<"details">>, OdErrorJson),

    NoCode = maps:get(<<"noCode">>, DetailsJson),
    CallCodeJson = maps:get(<<"callCode">>, DetailsJson),
    CallCode = lists:map(fun automation:store_type_from_json/1, CallCodeJson),
    FunCodeJson = maps:get(<<"funCode">>, DetailsJson),
    FunCode = lists:map(fun(Element) ->
        case Element of
            <<"system defaults">> -> default;
            _ -> element(2, {ok, _} = ip_utils:to_ip4_address(Element))
        end
    end, FunCodeJson),
    NullableCallCode = case maps:get(<<"nullableCallCode">>, DetailsJson, null) of
        null ->
            undefined;
        NullableCallCodeJson ->
            lists:map(fun atm_task_argument_value_builder:type_from_json/1, NullableCallCodeJson)
    end,

    ?ERR_LISTS(ErrorCtx, NoCode, CallCode, FunCode, NullableCallCode).


-spec to_http_code(t()) -> ?HTTP_400_BAD_REQUEST.
to_http_code(_) ->
    ?HTTP_400_BAD_REQUEST.


-spec to_errno(t()) -> {true, od_error:errno()}.
to_errno(_) ->
    {true, ?EINVAL}.
