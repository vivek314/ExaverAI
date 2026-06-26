-- Custom access token hook: injects firm_id into JWT claims at login/refresh
-- After applying this migration, activate the hook in the Supabase dashboard:
--   Authentication > Hooks > Custom Access Token Hook
--   Select function: public.custom_access_token_hook

CREATE OR REPLACE FUNCTION public.custom_access_token_hook(event jsonb)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    claims      jsonb;
    user_firm_id uuid;
BEGIN
    SELECT firm_id INTO user_firm_id
    FROM public.users
    WHERE id = (event ->> 'user_id')::uuid;

    claims := event -> 'claims';

    IF user_firm_id IS NOT NULL THEN
        claims := jsonb_set(claims, '{firm_id}', to_jsonb(user_firm_id::text));
    END IF;

    RETURN jsonb_set(event, '{claims}', claims);
END;
$$;

-- Auth admin must be able to call this function
GRANT EXECUTE ON FUNCTION public.custom_access_token_hook TO supabase_auth_admin;
REVOKE EXECUTE ON FUNCTION public.custom_access_token_hook FROM authenticated, anon, public;

-- Allow the hook to read firm_id from users at JWT-mint time (no user session exists yet)
GRANT SELECT ON public.users TO supabase_auth_admin;
