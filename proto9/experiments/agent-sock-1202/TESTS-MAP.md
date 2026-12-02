# test_agentd.py -> tests/ (round 8)

Every test of test_agentd.py and where it is now. Names unchanged; the method bodies are the same text (checked with ast.get_source_segment). Class names unchanged; TestRound4/5/6 are split over several files and get their helper methods from tests/helper_base.py (Round4, Round5, Round6).

| # | old (test_agentd.py) | new | before | after |
|---|---|---|---|---|
| 1 | TestRound6.test_kill9_then_restart_takes_over | tests/test_agent_dir.py TestRound6.test_kill9_then_restart_takes_over | ok | ok |
| 2 | TestRound6.test_marker_links_and_clean_stop | tests/test_agent_dir.py TestRound6.test_marker_links_and_clean_stop | ok | ok |
| 3 | TestRound6.test_per_process_dir_fallback_and_refusals | tests/test_agent_dir.py TestRound6.test_per_process_dir_fallback_and_refusals | ok | ok |
| 4 | TestRound6.test_second_agent_in_the_same_folder | tests/test_agent_dir.py TestRound6.test_second_agent_in_the_same_folder | ok | ok |
| 5 | TestRound6.test_second_agent_on_a_terminal | tests/test_agent_dir.py TestRound6.test_second_agent_on_a_terminal | ok | ok |
| 6 | TestRound6.test_zero_file_ops_in_both_directories | tests/test_agent_dir.py TestRound6.test_zero_file_ops_in_both_directories | ok | ok |
| 7 | TestHttpBrain.test_cancel_keeps_queue_and_work | tests/test_http_brain.py TestHttpBrain.test_cancel_keeps_queue_and_work | ok | ok |
| 8 | TestHttpBrain.test_https | tests/test_http_brain.py TestHttpBrain.test_https | ok | ok |
| 9 | TestHttpBrain.test_jline_cannot_raise | tests/test_http_brain.py TestHttpBrain.test_jline_cannot_raise | ok | ok |
| 10 | TestHttpBrain.test_reply_shapes | tests/test_http_brain.py TestHttpBrain.test_reply_shapes | ok | ok |
| 11 | TestHttpBrain.test_surrogate_in_request_text | tests/test_http_brain.py TestHttpBrain.test_surrogate_in_request_text | ok | ok |
| 12 | TestHttpBrain.test_unreachable_and_timeout | tests/test_http_brain.py TestHttpBrain.test_unreachable_and_timeout | ok | ok |
| 13 | TestRound4.test_api_key_never_leaks | tests/test_http_brain.py TestRound4.test_api_key_never_leaks | ok | ok |
| 14 | TestHttpEdges.test_body_ends | tests/test_http_edges.py TestHttpEdges.test_body_ends | ok | ok |
| 15 | TestHttpEdges.test_localhost_falls_back_to_ipv6 | tests/test_http_edges.py TestHttpEdges.test_localhost_falls_back_to_ipv6 | ok | ok |
| 16 | TestHttpEdges.test_redirect_continue_and_target | tests/test_http_edges.py TestHttpEdges.test_redirect_continue_and_target | ok | ok |
| 17 | TestLayout.test_config_needs_url_and_model | tests/test_layout.py TestLayout.test_config_needs_url_and_model | ok | ok |
| 18 | TestLayout.test_layout_and_permissions | tests/test_layout.py TestLayout.test_layout_and_permissions | ok | ok |
| 19 | TestLayout.test_refuses_foreign_or_open_directory | tests/test_layout.py TestLayout.test_refuses_foreign_or_open_directory | ok | ok |
| 20 | TestNoWrites.test_zero_file_ops_across_turns | tests/test_layout.py TestNoWrites.test_zero_file_ops_across_turns | ok | ok |
| 21 | TestLifecycle.test_broken_stderr | tests/test_lifecycle.py TestLifecycle.test_broken_stderr | ok | ok |
| 22 | TestLifecycle.test_not_a_socket_is_left_alone | tests/test_lifecycle.py TestLifecycle.test_not_a_socket_is_left_alone | ok | ok |
| 23 | TestLifecycle.test_second_instance_refused | tests/test_lifecycle.py TestLifecycle.test_second_instance_refused | ok | ok |
| 24 | TestLifecycle.test_shutdown_completes_when_dir_is_unreachable | tests/test_lifecycle.py TestLifecycle.test_shutdown_completes_when_dir_is_unreachable | ok | ok |
| 25 | TestLifecycle.test_sigkill_leaves_no_child | tests/test_lifecycle.py TestLifecycle.test_sigkill_leaves_no_child | ok | ok |
| 26 | TestLifecycle.test_signals_during_model_call_and_tool_always_exit | tests/test_lifecycle.py TestLifecycle.test_signals_during_model_call_and_tool_always_exit | ok | ok |
| 27 | TestLifecycle.test_stale_socket | tests/test_lifecycle.py TestLifecycle.test_stale_socket | ok | ok |
| 28 | TestLifecycle.test_stop_aborts_turn_and_drops_queue | tests/test_lifecycle.py TestLifecycle.test_stop_aborts_turn_and_drops_queue | ok | ok |
| 29 | TestPipes.test_ctl_in_delivery_and_refusals | tests/test_pipes.py TestPipes.test_ctl_in_delivery_and_refusals | ok | ok |
| 30 | TestPipes.test_idle_cpu_and_threads_with_pipes_open | tests/test_pipes.py TestPipes.test_idle_cpu_and_threads_with_pipes_open | ok | ok |
| 31 | TestPipes.test_leftover_pipe_on_start | tests/test_pipes.py TestPipes.test_leftover_pipe_on_start | ok | ok |
| 32 | TestPipes.test_over_long_line_without_newline_does_not_eat_the_next | tests/test_pipes.py TestPipes.test_over_long_line_without_newline_does_not_eat_the_next | ok | ok |
| 33 | TestPipes.test_say_in_delivery | tests/test_pipes.py TestPipes.test_say_in_delivery | ok | ok |
| 34 | TestRound4.test_autosave_backs_off_after_failures | tests/test_save.py TestRound4.test_autosave_backs_off_after_failures | ok | ok |
| 35 | TestRound4.test_stop_during_tool_with_autosave_then_restart | tests/test_save.py TestRound4.test_stop_during_tool_with_autosave_then_restart | ok | ok |
| 36 | TestSave.test_autosave_only_when_dirty | tests/test_save.py TestSave.test_autosave_only_when_dirty | ok | ok |
| 37 | TestSave.test_autosave_option_and_saved_on_every_clean_stop | tests/test_save.py TestSave.test_autosave_option_and_saved_on_every_clean_stop | ok | ok |
| 38 | TestSave.test_half_written_broken_and_old_format_save_files | tests/test_save.py TestSave.test_half_written_broken_and_old_format_save_files | ok | ok |
| 39 | TestSave.test_no_save_restart_starts_empty | tests/test_save.py TestSave.test_no_save_restart_starts_empty | ok | ok |
| 40 | TestSave.test_save_kill_restart_restores | tests/test_save.py TestSave.test_save_kill_restart_restores | ok | ok |
| 41 | TestRound5.test_autosave_still_goes_to_the_default_dir | tests/test_save_dir.py TestRound5.test_autosave_still_goes_to_the_default_dir | ok | ok |
| 42 | TestRound5.test_load_refused_when_busy_and_bad_saves_change_nothing | tests/test_save_dir.py TestRound5.test_load_refused_when_busy_and_bad_saves_change_nothing | ok | ok |
| 43 | TestRound5.test_relative_dirs_tool_vs_socket_and_ctl_in | tests/test_save_dir.py TestRound5.test_relative_dirs_tool_vs_socket_and_ctl_in | ok | ok |
| 44 | TestRound5.test_save_dir_load_and_no_load_options | tests/test_save_dir.py TestRound5.test_save_dir_load_and_no_load_options | ok | ok |
| 45 | TestRound5.test_save_to_dir_and_load_round_trip | tests/test_save_dir.py TestRound5.test_save_to_dir_and_load_round_trip | ok | ok |
| 46 | TestRound4.test_foreground_timeout_dies_on_cancel_stop_sigkill_sighup | tests/test_shell_kill.py TestRound4.test_foreground_timeout_dies_on_cancel_stop_sigkill_sighup | ok | ok |
| 47 | TestRound4.test_shell_kills_every_descendant | tests/test_shell_kill.py TestRound4.test_shell_kills_every_descendant | ok | ok |
| 48 | TestRound4.test_timeout_strings_and_duplicate_ids_on_cancel | tests/test_shell_kill.py TestRound4.test_timeout_strings_and_duplicate_ids_on_cancel | ok | ok |
| 49 | TestRound6.test_def_file_and_directory_forms | tests/test_startup.py TestRound6.test_def_file_and_directory_forms | ok | ok |
| 50 | TestRound6.test_startup_rules_and_precedence | tests/test_startup.py TestRound6.test_startup_rules_and_precedence | ok | ok |
| 51 | TestRound4.test_existing_directory_needs_the_marker | tests/test_startup_faults.py TestRound4.test_existing_directory_needs_the_marker | ok | ok |
| 52 | TestRound4.test_final_chmod_fails_or_is_ignored | tests/test_startup_faults.py TestRound4.test_final_chmod_fails_or_is_ignored | ok | ok |
| 53 | TestRound4.test_odd_bytes_in_dir_and_name | tests/test_startup_faults.py TestRound4.test_odd_bytes_in_dir_and_name | ok | ok |
| 54 | TestRound4.test_signals_while_starting | tests/test_startup_faults.py TestRound4.test_signals_while_starting | ok | ok |
| 55 | TestRound4.test_stop_after_shutdown_gets_a_final_line | tests/test_startup_faults.py TestRound4.test_stop_after_shutdown_gets_a_final_line | ok | ok |
| 56 | TestRound5.test_no_cap_and_cancel_stops_an_endless_turn | tests/test_tool_loop.py TestRound5.test_no_cap_and_cancel_stops_an_endless_turn | ok | ok |
| 57 | TestRound5.test_tools_run_in_cwd | tests/test_tool_loop.py TestRound5.test_tools_run_in_cwd | ok | ok |
| 58 | TestToolLoop.test_failed_turns_keep_their_work | tests/test_tool_loop.py TestToolLoop.test_failed_turns_keep_their_work | ok | ok |
| 59 | TestToolLoop.test_shell_read_write_edit | tests/test_tool_loop.py TestToolLoop.test_shell_read_write_edit | ok | ok |
| 60 | TestToolLoop.test_shell_timeout_cap_fifo_and_background | tests/test_tool_loop.py TestToolLoop.test_shell_timeout_cap_fifo_and_background | ok | ok |
| 61 | TestTools.test_malformed_requests_and_idle_connections | tests/test_use_tools.py TestTools.test_malformed_requests_and_idle_connections | ok | ok |
| 62 | TestTools.test_out_tools_and_closed_stdout | tests/test_use_tools.py TestTools.test_out_tools_and_closed_stdout | ok | ok |
| 63 | TestTools.test_reply_on_same_connection | tests/test_use_tools.py TestTools.test_reply_on_same_connection | ok | ok |
| 64 | TestTools.test_say_ask_ctl_tools | tests/test_use_tools.py TestTools.test_say_ask_ctl_tools | ok | ok |
| 65 | TestTools.test_state_answers_during_slow_model_call | tests/test_use_tools.py TestTools.test_state_answers_during_slow_model_call | ok | ok |
| 66 | TestTools.test_three_concurrent_asks_in_order | tests/test_use_tools.py TestTools.test_three_concurrent_asks_in_order | ok | ok |
| 67 | TestTools.test_tool_arguments_and_input | tests/test_use_tools.py TestTools.test_tool_arguments_and_input | ok | ok |
| 68 | TestTools.test_tools_from_odd_places | tests/test_use_tools.py TestTools.test_tools_from_odd_places | ok | ok |

68 tests, 68 ok after the move.
"before" = `python3 test_agentd.py -v` in this copy before the move (68 ok, 151.8 s). "after" = the last of four
`python3 run.py` runs after the move (runs 3 and 4 back to back: all 97 ok; run 2 had one failure, see below).

## Where the shared code went

- `tests/helper_sock.py`: the `agentd` namespace, SCRATCH/XDG/ENV/PROC_BASE, `request(DIR, ...)`, `ctl`, `state`,
  `dump`, `users`, `users_in_file`, `leftovers`, `kill_marked`, `mark`, `slurp`, `alive`, `wait_up`, `snapshot`,
  `Watch`, `cpu_ns`, `threads`, `InProc`, `call`, `put`, `write_json`, `message_problems`, `KIND`.
  `wipe` and `wait_for` come from `tests/helper.py` (the same text).
- `tests/helper_base.py`: `Base`; `Round4` (`wrapper`), `Round5` (`save_users`), `Round6` (`setUp`, `agent`,
  `refused`, `stop`, `ask`, `sent`, `head`).
- Used by one file only, so kept there: `RawSrv`, `OK_BODY`, `http_reply`, `brain_call` (test_http_edges.py),
  `Endless` (test_tool_loop.py), `read_pty` (test_agent_dir.py).

## Assertions

`self.assert...(` and `assert ` calls: 589 in test_agentd.py; 584 in the moved tests/test_*.py + 5 in the helpers
(`InProc.__exit__` 1, `Round6.refused` 2, `Round6.stop` 2; these were in the same helpers before) = 589.

## A flaky test (not changed)

`TestRound4.test_foreground_timeout_dies_on_cancel_stop_sigkill_sighup` (tests/test_shell_kill.py) waits for
`pgrep -f "sleep TAGn"` before `ctl cancel`, but the `ask` client it just started has that text in its own command
line, so the wait can end before the agent has even received the question; then cancel answers
"no turn in progress". Seen once in run.py run 2; alone, 3 of 42 runs from the new file failed, 0 of 42 from the old.
