from ksuid import KsuidMs

def generate_uid(prefix):

    return f"{prefix}_{KsuidMs()}"