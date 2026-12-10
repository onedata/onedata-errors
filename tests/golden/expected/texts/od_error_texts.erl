%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% This module implements od_error for 'od_error_texts'.
%%% @end
%%%-------------------------------------------------------------------
-module(od_error_texts).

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
to_json(?ERR_TEXTS(ErrorCtx, Path)) ->
    {PathJson, PathPrint} = case Path of
        undefined ->
            {null, <<"C:\\dir \"é’\""/utf8>>};
        _ ->
            {Path, Path}
    end,

    #{
        <<"id">> => ?ERR_TEXTS_ID,
        <<"ctx">> => od_error:ctx_to_json(ErrorCtx),
        <<"details">> => #{
            <<"path">> => PathJson
        },
        <<"description">> => od_error:format_description(
            "The path \"~ts\" with a backslash \\, \"quotes\", é and ’.",
            [PathPrint]
        ),
        <<"hint">> => <<"Use \"C:\\other\", é or ’."/utf8>>
    }.


-spec from_json(json_utils:json_map()) -> t().
from_json(OdErrorJson = #{<<"id">> := ?ERR_TEXTS_ID}) ->
    ErrorCtxJson = maps:get(<<"ctx">>, OdErrorJson, #{}),
    ErrorCtx = od_error:ctx_from_json(ErrorCtxJson),

    DetailsJson = maps:get(<<"details">>, OdErrorJson, #{}),

    Path = utils:null_to_undefined(maps:get(<<"path">>, DetailsJson, null)),

    ?ERR_TEXTS(ErrorCtx, Path).


-spec to_http_code(t()) -> ?HTTP_400_BAD_REQUEST.
to_http_code(_) ->
    ?HTTP_400_BAD_REQUEST.


-spec to_errno(t()) -> {true, od_error:errno()}.
to_errno(_) ->
    {true, ?EINVAL}.
