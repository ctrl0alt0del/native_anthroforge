#pragma once
#include "mesh.h"
#ifdef __cplusplus
extern "C" {
#endif
AF_API uint64_t af_guided_chart_refine(uint64_t footprint,int resolution,uint64_t cancel);
AF_API uint64_t af_guided_chart_capture(uint64_t footprint,uint64_t chart,uint64_t* fitted,uint64_t cancel);
AF_API uint64_t af_guided_chart_transfer(uint64_t footprint,uint64_t chart,uint64_t side,uint64_t cancel);
AF_API int af_guide_recover(uint64_t,const unsigned char*,const double*,double,double,double*,uint64_t);
AF_API int af_guide_section_coordinate(uint64_t,int,double,const double*,double,double*,uint64_t);
AF_API int af_guide_section_bounds(uint64_t,int,double,double,const double*,int,double*,uint64_t);
AF_API int af_guide_material_motion_scaled(uint64_t guide,uint64_t tissue,const double* base,const int* faces,int count,
                                    double clearance,double movement,double* motion,unsigned char* support,uint64_t cancel);
AF_API int af_guide_material_motion(uint64_t guide,uint64_t tissue,const double* base,const int* faces,int count,
                                    double clearance,double* motion,unsigned char* support,uint64_t cancel);
AF_API int af_guide_correct_scaled(uint64_t guide,const uint64_t* tissues,int count,const unsigned char* mask,
                            double clearance,double movement,double* xyz,uint64_t cancel);
AF_API int af_guide_correct(uint64_t guide,const uint64_t* tissues,int count,const unsigned char* mask,
                            double clearance,double* xyz,uint64_t cancel);
#ifdef __cplusplus
}
#endif
