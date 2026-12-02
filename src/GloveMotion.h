#pragma once
#include <math.h>

// Numerical repairs for the user's IMU-only filter. Gyro inputs are rad/s.
// A correct mathematical convention does not, by itself, establish that the
// live sensor mounting/yaw reference matches the source dataglove.
class GloveMotion {
 public:
  float w=1, x=0, y=0, z=0;
  float gain=0.1f;
  bool ready=false;

  bool beginFromGravity(float ax,float ay,float az) {
    const float n2=ax*ax+ay*ay+az*az;
    if (!isfinite(n2) || n2<1e-8f) return false;
    const float roll=atan2f(ay,az);
    const float pitch=atan2f(-ax,sqrtf(ay*ay+az*az));
    const float cr=cosf(roll*0.5f),sr=sinf(roll*0.5f);
    const float cp=cosf(pitch*0.5f),sp=sinf(pitch*0.5f);
    w=cr*cp; x=sr*cp; y=cr*sp; z=-sr*sp;
    ready=true; return true; // yaw is defined as zero here, not measured
  }

  bool update(float gx,float gy,float gz,float ax,float ay,float az,float dt) {
    if (!isfinite(gx)||!isfinite(gy)||!isfinite(gz)||!isfinite(ax)||
        !isfinite(ay)||!isfinite(az)||!isfinite(dt)||dt<=0) return false;
    if (!ready && !beginFromGravity(ax,ay,az)) return false;
    const float an2=ax*ax+ay*ay+az*az;
    if (!isfinite(an2)||an2<1e-8f) return false;
    const float ai=1.0f/sqrtf(an2);ax*=ai;ay*=ai;az*=ai;
    float dw=0.5f*(-x*gx-y*gy-z*gz);
    float dx=0.5f*( w*gx+y*gz-z*gy);
    float dy=0.5f*( w*gy-x*gz+z*gx);
    float dz=0.5f*( w*gz+x*gy-y*gx);
    const float ww=w*w,xx=x*x,yy=y*y,zz=z*z;
    const float s0=4*w*yy+2*y*ax+4*w*xx-2*x*ay;
    const float s1=4*x*zz-2*z*ax+4*ww*x-2*w*ay-4*x+8*x*xx+8*x*yy+4*x*az;
    const float s2=4*ww*y+2*w*ax+4*y*zz-2*z*ay-4*y+8*y*xx+8*y*yy+4*y*az;
    // Corrected: 4*x*x*z, not the extra-x term in the original sketch.
    const float s3=4*xx*z-2*x*ax+4*yy*z-2*y*ay;
    const float sn2=s0*s0+s1*s1+s2*s2+s3*s3;
    if (!isfinite(sn2)) return false;
    if (sn2>1e-12f) {
      const float inv=1.0f/sqrtf(sn2);
      dw-=gain*s0*inv;dx-=gain*s1*inv;dy-=gain*s2*inv;dz-=gain*s3*inv;
    }
    const float nw=w+dw*dt,nx=x+dx*dt,ny=y+dy*dt,nz=z+dz*dt;
    const float qn2=nw*nw+nx*nx+ny*ny+nz*nz;
    if (!isfinite(qn2)||qn2<1e-12f) {ready=false;return false;}
    const float qi=1.0f/sqrtf(qn2);w=nw*qi;x=nx*qi;y=ny*qi;z=nz*qi;
    return true;
  }

  void linearAcceleration(float ax,float ay,float az,float gravity,
                          float& bx,float& by,float& bz,
                          float& wx,float& wy,float& wz) const {
    bx=ax-2*(x*z-w*y)*gravity;
    by=ay-2*(w*x+y*z)*gravity;
    bz=az-(w*w-x*x-y*y+z*z)*gravity;
    // DU-ASL example _world fields are rotated BODY-LINEAR acceleration.
    wx=(1-2*(y*y+z*z))*bx+2*(x*y-w*z)*by+2*(x*z+w*y)*bz;
    wy=2*(x*y+w*z)*bx+(1-2*(x*x+z*z))*by+2*(y*z-w*x)*bz;
    wz=2*(x*z-w*y)*bx+2*(y*z+w*x)*by+(1-2*(x*x+y*y))*bz;
  }
};

inline float sourceFlexPercent(float raw,float flat,float bent) {
  const float span=flat-bent;
  if (!isfinite(raw)||!isfinite(span)||fabsf(span)<1.0f) return NAN;
  // Nominal 0=flat, 100=bent. Do not force source data into [0,1].
  // Source examples have out-of-endpoint excursions; do not silently clip.
  return 100.0f*(flat-raw)/span;
}
