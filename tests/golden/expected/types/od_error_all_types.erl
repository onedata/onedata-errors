%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% This module implements od_error for 'od_error_all_types'.
%%% @end
%%%-------------------------------------------------------------------
-module(od_error_all_types).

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
to_json(?ERR_ALL_TYPES(ErrorCtx, AaiService, AaiSubject, AtmDataType, AtmDataTypes, AtmStoreTypes, AtmTaskArgumentValueBuilderType, AtmTaskArgumentValueBuilderTypes, AtmWorkflowSchemaIds, Atom, Binaries, Binary, DnsServers, GriEntityType, Integer, InviteTokenType, Json, MetricConfig, OnedataError, Path, ProviderSupportStage, StorageSupportStage, TokenType, TscLayout, UnverifiedCaveat)) ->
    AaiServiceJson = aai:service_to_json(AaiService),
    AaiServicePrint = aai:service_to_printable(AaiService),
    AaiSubjectJson = aai:subject_to_json(AaiSubject),
    AaiSubjectPrint = aai:subject_to_printable(AaiSubject),
    AtmDataTypeJson = atm_data_type:type_to_json(AtmDataType),
    AtmDataTypesJson = lists:map(fun atm_data_type:type_to_json/1, AtmDataTypes),
    AtmDataTypesPrint = od_error:format_csv(AtmDataTypesJson),
    AtmStoreTypesJson = lists:map(fun automation:store_type_to_json/1, AtmStoreTypes),
    AtmStoreTypesPrint = od_error:format_csv(AtmStoreTypesJson),
    AtmTaskArgumentValueBuilderTypeJson = atm_task_argument_value_builder:type_to_json(AtmTaskArgumentValueBuilderType),
    AtmTaskArgumentValueBuilderTypesJson = lists:map(fun atm_task_argument_value_builder:type_to_json/1, AtmTaskArgumentValueBuilderTypes),
    AtmTaskArgumentValueBuilderTypesPrint = od_error:format_csv(AtmTaskArgumentValueBuilderTypesJson),
    AtmWorkflowSchemaIdsPrint = od_error:format_csv(AtmWorkflowSchemaIds),
    AtomJson = erlang:atom_to_binary(Atom, utf8),
    BinariesPrint = od_error:format_csv(Binaries),
    DnsServersJson = lists:map(fun
        (default) ->
            <<"system defaults">>;
        (Ip) ->
            element(2, {ok, _} = ip_utils:to_binary(Ip))
    end, DnsServers),
    DnsServersPrint = od_error:format_csv(DnsServersJson),
    GriEntityTypeJson = gri:serialize_type(GriEntityType),
    InviteTokenTypeJson = token_type:invite_type_to_str(InviteTokenType),
    JsonPrint = json_utils:encode(Json),
    MetricConfigJson = jsonable_record:to_json(MetricConfig, metric_config),
    MetricConfigPrint = metric_config:to_binary(MetricConfig),
    OnedataErrorJson = errors:to_json(OnedataError),
    OnedataErrorPrint = maps:get(<<"description">>, OnedataErrorJson),
    PathJson = str_utils:to_binary(filename:flatten(Path)),
    ProviderSupportStageJson = support_stage:serialize(provider, ProviderSupportStage),
    StorageSupportStageJson = support_stage:serialize(storage, StorageSupportStage),
    TokenTypeJson = token_type:to_json(TokenType),
    TokenTypePrint = token_type:to_printable(TokenType),
    TscLayoutPrint = od_error:format_csv(maps:fold(fun(TimeSeriesName, MetricNames, Acc) ->
        Acc ++ [str_utils:format_bin("~ts -> [~ts]", [TimeSeriesName, od_error:format_csv(MetricNames)])]
    end, [], TscLayout)),
    UnverifiedCaveatJson = caveats:to_json(UnverifiedCaveat),
    UnverifiedCaveatPrint = caveats:unverified_description(UnverifiedCaveat),

    #{
        <<"id">> => ?ERR_ALL_TYPES_ID,
        <<"ctx">> => od_error:ctx_to_json(ErrorCtx),
        <<"details">> => #{
            <<"aaiService">> => AaiServiceJson,
            <<"aaiSubject">> => AaiSubjectJson,
            <<"atmDataType">> => AtmDataTypeJson,
            <<"atmDataTypes">> => AtmDataTypesJson,
            <<"atmStoreTypes">> => AtmStoreTypesJson,
            <<"atmTaskArgumentValueBuilderType">> => AtmTaskArgumentValueBuilderTypeJson,
            <<"atmTaskArgumentValueBuilderTypes">> => AtmTaskArgumentValueBuilderTypesJson,
            <<"atmWorkflowSchemaIds">> => AtmWorkflowSchemaIds,
            <<"atom">> => AtomJson,
            <<"binaries">> => Binaries,
            <<"binary">> => Binary,
            <<"dnsServers">> => DnsServersJson,
            <<"griEntityType">> => GriEntityTypeJson,
            <<"integer">> => Integer,
            <<"inviteTokenType">> => InviteTokenTypeJson,
            <<"json">> => Json,
            <<"metricConfig">> => MetricConfigJson,
            <<"onedataError">> => OnedataErrorJson,
            <<"path">> => PathJson,
            <<"providerSupportStage">> => ProviderSupportStageJson,
            <<"storageSupportStage">> => StorageSupportStageJson,
            <<"tokenType">> => TokenTypeJson,
            <<"tscLayout">> => TscLayout,
            <<"unverifiedCaveat">> => UnverifiedCaveatJson
        },
        <<"description">> => od_error:format_description(
            "Every type: ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~ts, ~B, ~ts, ~ts, ~ts, ~ts, ~ts, ~w, ~w, ~ts, ~ts, ~ts.",
            [AaiServicePrint, AaiSubjectPrint, AtmDataTypeJson, AtmDataTypesPrint, AtmStoreTypesPrint, AtmTaskArgumentValueBuilderTypeJson, AtmTaskArgumentValueBuilderTypesPrint, AtmWorkflowSchemaIdsPrint, AtomJson, BinariesPrint, Binary, DnsServersPrint, GriEntityTypeJson, Integer, InviteTokenType, JsonPrint, MetricConfigPrint, OnedataErrorPrint, PathJson, ProviderSupportStage, StorageSupportStage, TokenTypePrint, TscLayoutPrint, UnverifiedCaveatPrint]
        )
    }.


-spec from_json(json_utils:json_map()) -> t().
from_json(OdErrorJson = #{<<"id">> := ?ERR_ALL_TYPES_ID}) ->
    ErrorCtxJson = maps:get(<<"ctx">>, OdErrorJson, #{}),
    ErrorCtx = od_error:ctx_from_json(ErrorCtxJson),

    DetailsJson = maps:get(<<"details">>, OdErrorJson),

    AaiServiceJson = maps:get(<<"aaiService">>, DetailsJson),
    AaiService = aai:service_from_json(AaiServiceJson),
    AaiSubjectJson = maps:get(<<"aaiSubject">>, DetailsJson),
    AaiSubject = aai:subject_from_json(AaiSubjectJson),
    AtmDataTypeJson = maps:get(<<"atmDataType">>, DetailsJson),
    AtmDataType = atm_data_type:type_from_json(AtmDataTypeJson),
    AtmDataTypesJson = maps:get(<<"atmDataTypes">>, DetailsJson),
    AtmDataTypes = lists:map(fun atm_data_type:type_from_json/1, AtmDataTypesJson),
    AtmStoreTypesJson = maps:get(<<"atmStoreTypes">>, DetailsJson),
    AtmStoreTypes = lists:map(fun automation:store_type_from_json/1, AtmStoreTypesJson),
    AtmTaskArgumentValueBuilderTypeJson = maps:get(<<"atmTaskArgumentValueBuilderType">>, DetailsJson),
    AtmTaskArgumentValueBuilderType = atm_task_argument_value_builder:type_from_json(AtmTaskArgumentValueBuilderTypeJson),
    AtmTaskArgumentValueBuilderTypesJson = maps:get(<<"atmTaskArgumentValueBuilderTypes">>, DetailsJson),
    AtmTaskArgumentValueBuilderTypes = lists:map(fun atm_task_argument_value_builder:type_from_json/1, AtmTaskArgumentValueBuilderTypesJson),
    AtmWorkflowSchemaIds = maps:get(<<"atmWorkflowSchemaIds">>, DetailsJson),
    AtomJson = maps:get(<<"atom">>, DetailsJson),
    Atom = erlang:binary_to_existing_atom(AtomJson, utf8),
    Binaries = maps:get(<<"binaries">>, DetailsJson),
    Binary = maps:get(<<"binary">>, DetailsJson),
    DnsServersJson = maps:get(<<"dnsServers">>, DetailsJson),
    DnsServers = lists:map(fun
        (<<"system defaults">>) ->
            default;
        (Ip) ->
            element(2, {ok, _} = ip_utils:to_ip4_address(Ip))
    end, DnsServersJson),
    GriEntityTypeJson = maps:get(<<"griEntityType">>, DetailsJson),
    GriEntityType = gri:deserialize_type(GriEntityTypeJson),
    Integer = maps:get(<<"integer">>, DetailsJson),
    InviteTokenTypeJson = maps:get(<<"inviteTokenType">>, DetailsJson),
    InviteTokenType = token_type:invite_type_from_str(InviteTokenTypeJson),
    Json = maps:get(<<"json">>, DetailsJson),
    MetricConfigJson = maps:get(<<"metricConfig">>, DetailsJson),
    MetricConfig = jsonable_record:from_json(MetricConfigJson, metric_config),
    OnedataErrorJson = maps:get(<<"onedataError">>, DetailsJson),
    OnedataError = errors:from_json(OnedataErrorJson),
    Path = maps:get(<<"path">>, DetailsJson),
    ProviderSupportStageJson = maps:get(<<"providerSupportStage">>, DetailsJson),
    ProviderSupportStage = support_stage:deserialize(provider, ProviderSupportStageJson),
    StorageSupportStageJson = maps:get(<<"storageSupportStage">>, DetailsJson),
    StorageSupportStage = support_stage:deserialize(storage, StorageSupportStageJson),
    TokenTypeJson = maps:get(<<"tokenType">>, DetailsJson),
    TokenType = token_type:from_json(TokenTypeJson),
    TscLayout = maps:get(<<"tscLayout">>, DetailsJson),
    UnverifiedCaveatJson = maps:get(<<"unverifiedCaveat">>, DetailsJson),
    UnverifiedCaveat = caveats:from_json(UnverifiedCaveatJson),

    ?ERR_ALL_TYPES(ErrorCtx, AaiService, AaiSubject, AtmDataType, AtmDataTypes, AtmStoreTypes, AtmTaskArgumentValueBuilderType, AtmTaskArgumentValueBuilderTypes, AtmWorkflowSchemaIds, Atom, Binaries, Binary, DnsServers, GriEntityType, Integer, InviteTokenType, Json, MetricConfig, OnedataError, Path, ProviderSupportStage, StorageSupportStage, TokenType, TscLayout, UnverifiedCaveat).


-spec to_http_code(t()) -> ?HTTP_400_BAD_REQUEST.
to_http_code(_) ->
    ?HTTP_400_BAD_REQUEST.


-spec to_errno(t()) -> {true, od_error:errno()}.
to_errno(_) ->
    {true, ?EINVAL}.
