from rest_framework.response import Response

def ok_response(data : dict, message : str="ok", status_code: int=200, content_type=None, pagination=None):
    
    response = {
        "data": data,
        "status": "success",
        "message":message,
        "code":status_code,
        "content_type":content_type,
        "error": {},
    }
    
        # Include pagination information if provided
    if pagination is not None:
        response.update(pagination)

    # return response
    return Response(response, status=status_code)

def error_response(status_code : int, message : str, error_details : dict):
    data = None
    
    response = {
        "data": data,
        "status": "failure",
        "error": {
            "message":message,
            "detail": error_details,
            "code": status_code,
        }
    }
    
    # return response
    return Response(response, status=status_code)
