/**
  ******************************************************************************
  * @file    hardware_rng.c
  * @brief   mbedTLS hardware entropy via STM32 RNG peripheral.
  ******************************************************************************
  */
#include "mbedtls_config.h"

#ifdef MBEDTLS_ENTROPY_HARDWARE_ALT

#include "main.h"
#include "mbedtls/entropy.h"
#include "mbedtls/entropy_poll.h"

static RNG_HandleTypeDef RNG_Handle;
static volatile uint32_t isInitialized = 0;

static void RNG_Init(void)
{
  if (isInitialized != 0U)
  {
    return;
  }

  __HAL_RCC_RNG_CLK_ENABLE();

  RNG_Handle.Instance = RNG;
  if (HAL_RNG_DeInit(&RNG_Handle) != HAL_OK)
  {
    return;
  }
  if (HAL_RNG_Init(&RNG_Handle) != HAL_OK)
  {
    return;
  }

  isInitialized = 1U;
}

int mbedtls_hardware_poll(void *Data, unsigned char *Output, size_t Len, size_t *oLen)
{
  uint32_t random_value;
  int ret = 0;

  (void)Data;
  RNG_Init();

  if (isInitialized == 0U)
  {
    return MBEDTLS_ERR_ENTROPY_SOURCE_FAILED;
  }

  *oLen = 0;
  while ((*oLen < Len) && (ret == 0))
  {
    if (HAL_RNG_GenerateRandomNumber(&RNG_Handle, &random_value) != HAL_OK)
    {
      ret = MBEDTLS_ERR_ENTROPY_SOURCE_FAILED;
      break;
    }

    for (uint8_t i = 0; (i < sizeof(random_value)) && (*oLen < Len); i++)
    {
      Output[*oLen] = (unsigned char)((random_value >> (8U * i)) & 0xFFU);
      (*oLen)++;
    }
  }

  if (__HAL_RNG_GET_FLAG(&RNG_Handle, (RNG_FLAG_CECS | RNG_FLAG_SECS)) != 0U)
  {
    *oLen = 0;
    ret = MBEDTLS_ERR_ENTROPY_SOURCE_FAILED;
  }

  return ret;
}

#endif /* MBEDTLS_ENTROPY_HARDWARE_ALT */
