GET_AGENCY_USERS = """
    SELECT 
        ag.id as agency_id,
        ag.agency_uid,
        ag.name as agency_name,
        u.name as agent_name,
        u.email as agent_email,
        u.deleted_at as agent_deleted_at
    FROM 
        portal.agencies  ag
    LEFT JOIN portal.agency_users au ON ag.id = au.agency_id
    LEFT JOIN portal.users u ON au.user_id  = u.id
    WHERE ag.approved = 1
"""