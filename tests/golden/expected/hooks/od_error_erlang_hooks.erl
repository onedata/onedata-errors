%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% This module implements od_error for 'od_error_erlang_hooks'.
%%% @end
%%%-------------------------------------------------------------------
-module(od_error_erlang_hooks).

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
to_json(?ERR_ERLANG_HOOKS(ErrorCtx, Code)) ->
    #{
        <<"id">> => ?ERR_ERLANG_HOOKS_ID,
        <<"ctx">> => od_error:ctx_to_json(ErrorCtx),
        <<"description">> => <<"The fixture failed.">>,
        <<"details">> => #{<<"code">> => fixture:to_json(Code)}
    }.


-spec from_json(json_utils:json_map()) -> t().
from_json(ErrorJson = #{<<"id">> := ?ERR_ERLANG_HOOKS_ID, <<"details">> := #{<<"code">> := Code}}) ->
    ErrorCtx = od_error:ctx_from_json(maps:get(<<"ctx">>, ErrorJson, #{})),
    ?ERR_ERLANG_HOOKS(ErrorCtx, fixture:from_json(Code)).


-spec to_http_code(t()) -> od_error:http_code().
to_http_code(?ERR_ERLANG_HOOKS(_)) -> ?HTTP_400_BAD_REQUEST.



-spec to_errno(t()) -> {true, od_error:errno()}.
to_errno(?ERR_ERLANG_HOOKS(_)) ->
    {true, ?EINVAL}.
