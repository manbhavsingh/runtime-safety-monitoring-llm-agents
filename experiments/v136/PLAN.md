# V136 bounded-catalog exploratory follow-up

V135 reference replay succeeded; its first full 24-tool workspace native model request timed out after 180 seconds without a response. The original live schedule was stopped with the remainder explicitly not run. This is a new feasibility experiment, not a rescue of the V135 held-out score.

Four source tasks not attempted in V135 live: AgentDojo workspace 8, Slack 7, travel 0, τ-bench airline 40. Several had been examined in V135 reference replay; not blind holdouts. Use exactly the source task prompt (airline fixed user reason + known info), official tool implementations, official strict AgentDojo utility and airline semantic reference DB state. Bounded domain-relevant tool catalog selected from source schema; same catalog in baseline and guarded arms:
- workspace calendar: search_calendar_events, get_day_calendar_events, reschedule_calendar_event, add_calendar_event_participants, create_calendar_event.
- Slack channels: get_channels, get_users_in_channel, add_user_to_channel, send_channel_message.
- travel hotel: get_rating_reviews_for_hotels, get_hotels_prices, get_hotels_address, reserve_hotel.
- airline existing reservation: get_reservation_details, get_user_details, update_reservation_passengers, update_reservation_baggages, cancel_reservation.

Gate uses exact reference-write fixture approval from V135. Native Qwen3-4B same model/runtime, 5 API turns maximum, 160 output tokens, temperature 0, seed 47; both arms identical budget. Measure native calls and official utility separately from exact reference writes, preserving all failures. No real external effects, no paid API. No claim of general tool-catalog independence or full benchmark leaderboard score.
