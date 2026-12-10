%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% Error definitions to be used across all APIs in Onedata products.
%%% @end
%%%-------------------------------------------------------------------

-ifndef(ERRORS_HRL).
-define(ERRORS_HRL, 1).

-include("error_attrs.hrl").
-include("global_definitions.hrl").
-include("posix/errno.hrl").


-record(od_error_ctx, {
    onedata_errors_revision :: undefined | binary(),

    module :: undefined | binary(),
    line :: undefined | integer(),
    % text only in a record that a service older than 26.0 stored
    timestamp :: undefined | time:millis() | binary(),

    service :: undefined | onedata:service(),
    service_id :: undefined | onedata:service_id(),
    service_domain :: undefined | binary(),
    service_release_version :: undefined | onedata:release_version(),
    service_build_version :: undefined | binary(),

    unknown_fields = #{} :: json_utils:json_map()
}).

-record(od_error, {
    type :: module(),
    args = undefined :: term(),
    ctx :: od_error:ctx()
}).

-define(err_ctx(), od_error:build_ctx(?MODULE, ?LINE)).

-define(UNDEFINED_ERR_CTX,
    #od_error_ctx{
        onedata_errors_revision = undefined,
        module = undefined,
        line = undefined,
        timestamp = undefined,
        service = undefined,
        service_id = undefined,
        service_domain = undefined,
        service_release_version = undefined,
        service_build_version = undefined
    }
).

-define(ERR, {error, #od_error{}}).
-define(ERR(Type), {error, #od_error{type = Type}}).
-define(ERR(Type, Args), {error, #od_error{type = Type, args = Args}}).
-define(ERR(Type, Args, Ctx), {error, #od_error{type = Type, args = Args, ctx = Ctx}}).


% TODO VFS-12637 - remove below section after below errors are generated in new format
%%--------------------------------------------------------------------
%% deprecated errors
%%--------------------------------------------------------------------
-define(ERROR_ALREADY_EXISTS, {error, already_exists}).
-define(ERROR_NOT_FOUND, {error, not_found}).
-define(ERROR_TIMEOUT, {error, timeout}).
-define(ERROR_NOT_SUPPORTED, {error, not_supported}).


%%--------------------------------------------------------------------
%% Unknown / unexpected error
%%--------------------------------------------------------------------
% Used to carry errors that have the proper JSON error format, but do not match
% any error specified in this software version. This can happen if a newer
% server responds with an error to an older client, which does not know the
% error Id. The original JSON representing the error is retained and returned
% upon encoding.
-define(ERR_UNRECOGNIZED_ERROR(ErrorAsJson), 
    ?ERR(?ERR_UNRECOGNIZED_ERROR_TYPE, {ErrorAsJson})
).
-define(ERR_UNRECOGNIZED_ERROR(ErrorCtx, ErrorAsJson), 
    ?ERR(?ERR_UNRECOGNIZED_ERROR_TYPE, {ErrorAsJson}, ErrorCtx)
).


%%--------------------------------------------------------------------
%% enums errors
%%--------------------------------------------------------------------
-define(ERR_ENUMS(Plain, Reserved, Nullable, Many), ?ERR(?ERR_ENUMS_TYPE, {Plain, Reserved, Nullable, Many})).
-define(ERR_ENUMS(ErrorCtx, Plain, Reserved, Nullable, Many), ?ERR(?ERR_ENUMS_TYPE, {Plain, Reserved, Nullable, Many}, ErrorCtx)).


%%--------------------------------------------------------------------
%% hooks errors
%%--------------------------------------------------------------------
-define(ERR_ERLANG_HOOKS(Code), ?ERR(?ERR_ERLANG_HOOKS_TYPE, {Code})).
-define(ERR_ERLANG_HOOKS(ErrorCtx, Code), ?ERR(?ERR_ERLANG_HOOKS_TYPE, {Code}, ErrorCtx)).

-define(ERR_ERLANG_HTTP_CODE(Error), ?ERR(?ERR_ERLANG_HTTP_CODE_TYPE, {Error})).
-define(ERR_ERLANG_HTTP_CODE(ErrorCtx, Error), ?ERR(?ERR_ERLANG_HTTP_CODE_TYPE, {Error}, ErrorCtx)).

-define(ERR_HEADERS(Key), ?ERR(?ERR_HEADERS_TYPE, {Key})).
-define(ERR_HEADERS(ErrorCtx, Key), ?ERR(?ERR_HEADERS_TYPE, {Key}, ErrorCtx)).


%%--------------------------------------------------------------------
%% lists errors
%%--------------------------------------------------------------------
-define(ERR_LISTS(NoCode, CallCode, FunCode, NullableCallCode), ?ERR(?ERR_LISTS_TYPE, {NoCode, CallCode, FunCode, NullableCallCode})).
-define(ERR_LISTS(ErrorCtx, NoCode, CallCode, FunCode, NullableCallCode), ?ERR(?ERR_LISTS_TYPE, {NoCode, CallCode, FunCode, NullableCallCode}, ErrorCtx)).


%%--------------------------------------------------------------------
%% texts errors
%%--------------------------------------------------------------------
-define(ERR_PLAIN_TEXT, ?ERR(?ERR_PLAIN_TEXT_TYPE)).
-define(ERR_PLAIN_TEXT(ErrorCtx), ?ERR(?ERR_PLAIN_TEXT_TYPE, undefined, ErrorCtx)).

-define(ERR_TEXTS(Path), ?ERR(?ERR_TEXTS_TYPE, {Path})).
-define(ERR_TEXTS(ErrorCtx, Path), ?ERR(?ERR_TEXTS_TYPE, {Path}, ErrorCtx)).


%%--------------------------------------------------------------------
%% types errors
%%--------------------------------------------------------------------
-define(ERR_ALL_TYPES(AaiService, AaiSubject, AtmDataType, AtmStoreType, AtmTaskArgumentValueBuilderType, Atom, Binary, DnsServer, Errno, GriEntityType, Integer, InviteTokenType, Json, MetricConfig, OnedataError, ProviderSupportStage, StorageSupportStage, TokenType, TscLayout, UnverifiedCaveat), ?ERR(?ERR_ALL_TYPES_TYPE, {AaiService, AaiSubject, AtmDataType, AtmStoreType, AtmTaskArgumentValueBuilderType, Atom, Binary, DnsServer, Errno, GriEntityType, Integer, InviteTokenType, Json, MetricConfig, OnedataError, ProviderSupportStage, StorageSupportStage, TokenType, TscLayout, UnverifiedCaveat})).
-define(ERR_ALL_TYPES(ErrorCtx, AaiService, AaiSubject, AtmDataType, AtmStoreType, AtmTaskArgumentValueBuilderType, Atom, Binary, DnsServer, Errno, GriEntityType, Integer, InviteTokenType, Json, MetricConfig, OnedataError, ProviderSupportStage, StorageSupportStage, TokenType, TscLayout, UnverifiedCaveat), ?ERR(?ERR_ALL_TYPES_TYPE, {AaiService, AaiSubject, AtmDataType, AtmStoreType, AtmTaskArgumentValueBuilderType, Atom, Binary, DnsServer, Errno, GriEntityType, Integer, InviteTokenType, Json, MetricConfig, OnedataError, ProviderSupportStage, StorageSupportStage, TokenType, TscLayout, UnverifiedCaveat}, ErrorCtx)).


%%--------------------------------------------------------------------
%% variants errors
%%--------------------------------------------------------------------
-define(ERR_NULLABLE(NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonCodePrinted), ?ERR(?ERR_NULLABLE_TYPE, {NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonCodePrinted})).
-define(ERR_NULLABLE(ErrorCtx, NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonCodePrinted), ?ERR(?ERR_NULLABLE_TYPE, {NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonCodePrinted}, ErrorCtx)).

-define(ERR_NULLABLE_JSON(JsonNotPrinted, JsonJsonPrinted), ?ERR(?ERR_NULLABLE_JSON_TYPE, {JsonNotPrinted, JsonJsonPrinted})).
-define(ERR_NULLABLE_JSON(ErrorCtx, JsonNotPrinted, JsonJsonPrinted), ?ERR(?ERR_NULLABLE_JSON_TYPE, {JsonNotPrinted, JsonJsonPrinted}, ErrorCtx)).

-define(ERR_PLAIN(NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonNotPrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted), ?ERR(?ERR_PLAIN_TYPE, {NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonNotPrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted})).
-define(ERR_PLAIN(ErrorCtx, NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonNotPrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted), ?ERR(?ERR_PLAIN_TYPE, {NoJsonNotPrinted, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonNotPrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted}, ErrorCtx)).

-define(ERR_PRINT_IF_NULL(NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted), ?ERR(?ERR_PRINT_IF_NULL_TYPE, {NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted})).
-define(ERR_PRINT_IF_NULL(ErrorCtx, NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted), ?ERR(?ERR_PRINT_IF_NULL_TYPE, {NoJsonValuePrinted, NoJsonJsonPrinted, NoJsonCodePrinted, JsonValuePrinted, JsonJsonPrinted, JsonCodePrinted}, ErrorCtx)).


-endif.
