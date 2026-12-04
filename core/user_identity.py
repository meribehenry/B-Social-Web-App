import hashlib


def get_user_identity(request, use_ip=False, use_id=False) -> str:

    # If user is authenticated
    if not use_ip or use_id or (not use_ip or not use_id):
        if request.user and request.user.is_authenticated:
            return f"user:{request.user.id}"


    if not use_id or use_ip or (not use_ip or not use_id):
        x_forward = request.headers.get("HTTP_X_FORWARDED_FOR")
        ip_address = x_forward if x_forward else request.headers.get("REMOTE_ADDR")
        user_agent = request.headers.get("HTTP_User_Agent", "")

        key = f"{ip_address}+{user_agent}".encode('utf-8')

        return f"anon:{hashlib.sha256(key).hexdigest()}"