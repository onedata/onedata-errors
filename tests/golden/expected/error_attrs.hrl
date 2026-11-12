%%%-------------------------------------------------------------------
%%% This file has been automatically generated - DO NOT EDIT!!!
%%%
%%% @copyright (C) 2025 Onedata (onedata.org)
%%% This software is released under the MIT license
%%% cited in 'LICENSE.txt'.
%%% @end
%%%-------------------------------------------------------------------
%%% @doc
%%% Error attributes to be used across all APIs in Onedata products.
%%% @end
%%%-------------------------------------------------------------------

-ifndef(ERROR_ATTRS_HRL).
-define(ERROR_ATTRS_HRL, 1).


% TODO VFS-12637 - remove this section after below errors are generated in new format
%%--------------------------------------------------------------------
%% deprecated errors
%%--------------------------------------------------------------------
-define(ERROR_ALREADY_EXISTS_ID, <<"alreadyExists">>).
-define(ERROR_ALREADY_EXISTS_TYPE, od_error_already_exists).

-define(ERROR_NOT_FOUND_ID, <<"notFound">>).
-define(ERROR_NOT_FOUND_TYPE, od_error_not_found).

-define(ERROR_NOT_SUPPORTED_ID, <<"notSupported">>).
-define(ERROR_NOT_SUPPORTED_TYPE, od_error_not_supported).

-define(ERROR_TIMEOUT_ID, <<"timeout">>).
-define(ERROR_TIMEOUT_TYPE, od_error_timeout).


%%--------------------------------------------------------------------
%% Unknown / unexpected error
%%--------------------------------------------------------------------
-define(ERR_UNRECOGNIZED_ERROR_TYPE, od_error_unrecognized_error).


%%--------------------------------------------------------------------
%% enums errors
%%--------------------------------------------------------------------
-define(ERR_ENUMS_ID, <<"enums">>).
-define(ERR_ENUMS_TYPE, od_error_enums).


%%--------------------------------------------------------------------
%% hooks errors
%%--------------------------------------------------------------------
-define(ERR_ERLANG_HOOKS_ID, <<"erlangHooks">>).
-define(ERR_ERLANG_HOOKS_TYPE, od_error_erlang_hooks).

-define(ERR_ERLANG_HTTP_CODE_ID, <<"erlangHttpCode">>).
-define(ERR_ERLANG_HTTP_CODE_TYPE, od_error_erlang_http_code).

-define(ERR_HEADERS_ID, <<"headers">>).
-define(ERR_HEADERS_TYPE, od_error_headers).


%%--------------------------------------------------------------------
%% lists errors
%%--------------------------------------------------------------------
-define(ERR_LISTS_ID, <<"lists">>).
-define(ERR_LISTS_TYPE, od_error_lists).


%%--------------------------------------------------------------------
%% texts errors
%%--------------------------------------------------------------------
-define(ERR_PLAIN_TEXT_ID, <<"plainText">>).
-define(ERR_PLAIN_TEXT_TYPE, od_error_plain_text).

-define(ERR_TEXTS_ID, <<"texts">>).
-define(ERR_TEXTS_TYPE, od_error_texts).


%%--------------------------------------------------------------------
%% types errors
%%--------------------------------------------------------------------
-define(ERR_ALL_TYPES_ID, <<"allTypes">>).
-define(ERR_ALL_TYPES_TYPE, od_error_all_types).


%%--------------------------------------------------------------------
%% variants errors
%%--------------------------------------------------------------------
-define(ERR_NULLABLE_ID, <<"nullable">>).
-define(ERR_NULLABLE_TYPE, od_error_nullable).

-define(ERR_NULLABLE_JSON_ID, <<"nullableJson">>).
-define(ERR_NULLABLE_JSON_TYPE, od_error_nullable_json).

-define(ERR_PLAIN_ID, <<"plain">>).
-define(ERR_PLAIN_TYPE, od_error_plain).

-define(ERR_PRINT_IF_NULL_ID, <<"printIfNull">>).
-define(ERR_PRINT_IF_NULL_TYPE, od_error_print_if_null).


%%--------------------------------------------------------------------
%% Error ID to type mapping
%%--------------------------------------------------------------------
-define(ERROR_ID_TO_TYPE_MAPPING, #{
    % TODO VFS-12637 - remove below cases after below errors are generated in new format
    ?ERROR_ALREADY_EXISTS_ID => ?ERROR_ALREADY_EXISTS_TYPE,
    ?ERROR_NOT_FOUND_ID => ?ERROR_NOT_FOUND_TYPE,
    ?ERROR_NOT_SUPPORTED_ID => ?ERROR_NOT_SUPPORTED_TYPE,
    ?ERROR_TIMEOUT_ID => ?ERROR_TIMEOUT_TYPE,
    ?ERR_ENUMS_ID => ?ERR_ENUMS_TYPE,
    ?ERR_ERLANG_HOOKS_ID => ?ERR_ERLANG_HOOKS_TYPE,
    ?ERR_ERLANG_HTTP_CODE_ID => ?ERR_ERLANG_HTTP_CODE_TYPE,
    ?ERR_HEADERS_ID => ?ERR_HEADERS_TYPE,
    ?ERR_LISTS_ID => ?ERR_LISTS_TYPE,
    ?ERR_PLAIN_TEXT_ID => ?ERR_PLAIN_TEXT_TYPE,
    ?ERR_TEXTS_ID => ?ERR_TEXTS_TYPE,
    ?ERR_ALL_TYPES_ID => ?ERR_ALL_TYPES_TYPE,
    ?ERR_NULLABLE_ID => ?ERR_NULLABLE_TYPE,
    ?ERR_NULLABLE_JSON_ID => ?ERR_NULLABLE_JSON_TYPE,
    ?ERR_PLAIN_ID => ?ERR_PLAIN_TYPE,
    ?ERR_PRINT_IF_NULL_ID => ?ERR_PRINT_IF_NULL_TYPE
}).


-endif.
