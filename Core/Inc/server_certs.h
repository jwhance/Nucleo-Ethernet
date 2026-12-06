#ifndef SERVER_CERTS_H
#define SERVER_CERTS_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

extern const uint8_t server_cert_pem[];
extern const size_t server_cert_pem_len;
extern const uint8_t server_key_pem[];
extern const size_t server_key_pem_len;

#ifdef __cplusplus
}
#endif

#endif /* SERVER_CERTS_H */
