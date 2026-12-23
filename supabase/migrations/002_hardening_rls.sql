alter table public.fraud_numbers enable row level security;
alter table public.call_logs enable row level security;
alter table public.reports enable row level security;

create policy "service_role_all_fraud_numbers" on public.fraud_numbers for all using (auth.role() = 'service_role');
create policy "service_role_all_call_logs" on public.call_logs for all using (auth.role() = 'service_role');
create policy "service_role_all_reports" on public.reports for all using (auth.role() = 'service_role');
