"""Keep and classify the one reviewed upstream deprecated exception diagnostic."""
from pathlib import Path
import re
from .model import sha256


HEADER = 'Transfer_TransferDeadLoop.hxx'
HEADER_SHA256 = '303B05219D65CE157D5AE611CCF778B160086C837F3AF0268CCFEE1763716057'
MESSAGE = "'Transfer_TransferDeadLoop' is deprecated: This exception is no longer thrown; dead loop handling uses local status flags [-Wdeprecated-declarations]"
GET_MESSAGE = "'GetMessageString' is deprecated: Use what() instead [-Wdeprecated-declarations]"
FAILURE_HEADER_SHA256 = '4ECF579B7F80CFC908C41C84F1862D4361B7AB01F74CD858689D319EB7B639D5'


def review(log, discovery):
    warnings = [line.split('warning:', 1)[1].strip() for line in log.splitlines() if re.search(r'\bwarning:', line)]
    if not warnings: return []
    rules = {MESSAGE: (HEADER, HEADER_SHA256), GET_MESSAGE: ('Standard_Failure.hxx', FAILURE_HEADER_SHA256)}
    result = []
    for message in dict.fromkeys(warnings):
        if message not in rules:
            raise ValueError('Unreviewed exception source diagnostic or changed upstream declaration')
        name, digest = rules[message]
        headers = [row for row in discovery['headers'] if row['include'] == name]
        if len(headers) != 1 or headers[0]['sha256'] != digest or sha256(Path(headers[0]['path'])) != digest:
            raise ValueError('Unreviewed exception source diagnostic or changed upstream declaration')
        if message == GET_MESSAGE:
            origins = re.findall(r"([^\r\n]+Standard_Failure\.hxx):59:\d+: note: 'GetMessageString' has been explicitly marked deprecated here", log)
            if not origins or any(sha256(Path(origin)) != digest for origin in origins):
                raise ValueError('Deprecated getter warning lacks its original Standard_Failure declaration note')
        result.append({'kind': 'upstream_deprecated_public_exception' if message == MESSAGE else 'upstream_deprecated_exception_getter',
                       'header': headers[0]['path'], 'header_sha256': digest, 'message': message,
                       'count': warnings.count(message), 'policy': 'keep_API_and_original_diagnostics_no_suppression'})
    return result
