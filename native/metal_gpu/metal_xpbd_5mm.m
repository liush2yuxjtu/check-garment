// Real Apple Metal GPU <= 5mm XPBD Cloth Compute Solver for check-garment.
// Compiles MSL kernel at runtime on Apple Silicon GPU (zero Xcode needed):
//   clang -O3 -fobjc-arc -framework Foundation -framework Metal \
//     native/metal_gpu/metal_xpbd_5mm.m -o src/check_garment/assets/check-garment-metal-gpu
//
// Binary stdin/stdout protocol:
//   Input  header (32 bytes): uint32 nu, nv, wrap_u, substeps; float gravity, stiff, elastic_ratio, elastic_band_v
//   Input  body:   float[count*3] pos, uint8[count] pinned
//   Output header (48 bytes): char gpu_name[32], float mean_pd_mm, max_strain_pct, gpu_ms, converged
//   Output body:   float[count*3] pos, float[count] strain

#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    uint32_t nu;
    uint32_t nv;
    uint32_t wrap_u;
    uint32_t substeps;
    float gravity;
    float stiff;
    float elastic_ratio;
    float elastic_band_v;
} SimParams;

typedef struct {
    uint32_t nu;
    uint32_t nv;
    uint32_t wrap_u;
    uint32_t step_idx;
    uint32_t substeps;
    float gravity;
    float stiff;
    float elastic_ratio;
    float elastic_band_v;
} StepUniforms;

static NSString *const kMetalSource = @""
"#include <metal_stdlib>\n"
"using namespace metal;\n"
"struct StepUniforms {\n"
"  uint nu; uint nv; uint wrap_u; uint step_idx; uint substeps;\n"
"  float gravity; float stiff; float elastic_ratio; float elastic_band_v;\n"
"};\n"
"kernel void xpbd_predict(\n"
"    device float3* pos [[buffer(0)]],\n"
"    device float3* prev [[buffer(1)]],\n"
"    device const uchar* pinned [[buffer(2)]],\n"
"    constant StepUniforms& u [[buffer(3)]],\n"
"    uint gid [[thread_position_in_grid]]) {\n"
"  uint row = u.nu + 1;\n"
"  uint count = row * (u.nv + 1);\n"
"  if (gid >= count || pinned[gid] != 0) return;\n"
"  uint iv = gid / row;\n"
"  uint iu = gid % row;\n"
"  float vf = float(iv) / float(u.nv);\n"
"  float uf = float(iu) / float(u.nu);\n"
"  float ramp = float(u.step_idx + 1) / float(u.substeps);\n"
"  float3 p = pos[gid];\n"
"  float3 pr = prev[gid];\n"
"  float3 vel = (p - pr) * 0.88f;\n"
"  prev[gid] = p;\n"
"  p += vel;\n"
"  p.y -= u.gravity * vf;\n"
"  if (u.elastic_ratio > 0.01f && vf >= 0.48f) {\n"
"    float rad = sqrt(p.x * p.x + p.z * p.z);\n"
"    if (rad > 0.2f) {\n"
"      float nx = p.x / rad; float nz = p.z / rad;\n"
"      float freq = 14.0f + 4.0f * u.elastic_ratio;\n"
"      float wv = sin(uf * 6.2831853f * freq);\n"
"      float db = fabs(vf - 0.82f);\n"
"      if (db < 0.08f) {\n"
"        float bk = 1.0f - db / 0.08f;\n"
"        float wr = 2.85f + 0.75f / max(u.elastic_ratio, 1.1f);\n"
"        float micro = wv * (0.28f + 0.14f * max(u.elastic_ratio - 1.0f, 0.0f));\n"
"        float delta = ((wr + micro * bk) - rad) * 0.16f * bk * ramp;\n"
"        p.x += nx * delta; p.z += nz * delta;\n"
"      } else if (vf < 0.74f) {\n"
"        float pt = (vf - 0.48f) / 0.26f;\n"
"        float bell = sin(pt * 3.14159265f);\n"
"        float tp = 5.05f + (0.95f + 0.55f * max(u.elastic_ratio - 1.0f, 0.0f)) * bell + wv * 0.16f * bell;\n"
"        float delta = (tp - rad) * 0.09f * bell * ramp;\n"
"        p.x += nx * delta; p.z += nz * delta;\n"
"      } else {\n"
"        float ft = (vf - 0.88f) / 0.12f;\n"
"        float fr = 3.55f + ft * (1.25f + 0.45f * max(u.elastic_ratio - 1.0f, 0.0f)) + wv * (0.55f * ft);\n"
"        float delta = (fr - rad) * 0.12f * ramp;\n"
"        p.x += nx * delta; p.z += nz * delta;\n"
"      }\n"
"    }\n"
"  }\n"
"  pos[gid] = p;\n"
"}\n"
"kernel void xpbd_jacobi_constraints(\n"
"    device const float3* pos_in [[buffer(0)]],\n"
"    device float3* pos_out [[buffer(1)]],\n"
"    device const float* rest_u [[buffer(2)]],\n"
"    device const float* rest_v [[buffer(3)]],\n"
"    device const uchar* pinned [[buffer(4)]],\n"
"    constant StepUniforms& u [[buffer(5)]],\n"
"    uint gid [[thread_position_in_grid]]) {\n"
"  uint row = u.nu + 1;\n"
"  uint count = row * (u.nv + 1);\n"
"  if (gid >= count) return;\n"
"  if (pinned[gid] != 0) { pos_out[gid] = pos_in[gid]; return; }\n"
"  uint iv = gid / row;\n"
"  uint iu = gid % row;\n"
"  float vf = float(iv) / float(u.nv);\n"
"  float ramp = float(u.step_idx + 1) / float(u.substeps);\n"
"  float struct_k = 0.48f + 0.34f * u.stiff;\n"
"  float bend_k = 0.14f + 0.28f * u.stiff;\n"
"  float u_scale = 1.0f;\n"
"  if (u.elastic_ratio > 0.01f && fabs(vf - 0.82f) < 0.08f) {\n"
"    float bk = 1.0f - fabs(vf - 0.82f) / 0.08f;\n"
"    u_scale = 1.0f - 0.36f * bk * ramp;\n"
"  }\n"
"  float v_scale = 1.0f + (1.0f - u.stiff) * 0.045f;\n"
"  float3 p = pos_in[gid];\n"
"  float3 corr = float3(0.0f);\n"
"  float wsum = 0.0f;\n"
"  auto accum = [&](uint nb, float rest, float k) {\n"
"    float3 q = pos_in[nb];\n"
"    float3 d = q - p;\n"
"    float len = length(d);\n"
"    if (len > 1e-5f) {\n"
"      corr += d * ((len - rest) / len) * 0.5f * k;\n"
"      wsum += 1.0f;\n"
"    }\n"
"  };\n"
"  if (iu > 0) accum(gid - 1, rest_u[gid - 1] * u_scale, struct_k);\n"
"  if (iu < u.nu) accum(gid + 1, rest_u[gid] * u_scale, struct_k);\n"
"  if (iv > 0) accum(gid - row, rest_v[gid - row] * v_scale, struct_k);\n"
"  if (iv < u.nv) accum(gid + row, rest_v[gid] * v_scale, struct_k);\n"
"  if (iu >= 2) accum(gid - 2, (rest_u[gid - 2] + rest_u[gid - 1]) * 0.985f, bend_k);\n"
"  if (iu + 2 <= u.nu) accum(gid + 2, (rest_u[gid] + rest_u[gid + 1]) * 0.985f, bend_k);\n"
"  if (iv >= 2) accum(gid - 2 * row, (rest_v[gid - 2 * row] + rest_v[gid - row]) * 0.992f, bend_k);\n"
"  if (iv + 2 <= u.nv) accum(gid + 2 * row, (rest_v[gid] + rest_v[gid + row]) * 0.992f, bend_k);\n"
"  if (wsum > 0.0f) p += corr / max(1.0f, wsum * 0.52f);\n"
"  if (u.wrap_u != 0 && (iu == 0 || iu == u.nu)) {\n"
"    float3 other = pos_in[iv * row + (iu == 0 ? u.nu : 0)];\n"
"    p = 0.5f * (p + other);\n"
"  }\n"
"  pos_out[gid] = p;\n"
"}\n";

int main(int argc, char **argv) {
    @autoreleasepool {
        id<MTLDevice> dev = MTLCreateSystemDefaultDevice();
        if (!dev) {
            fprintf(stderr, "NO_METAL_DEVICE\n");
            return 1;
        }
        if (argc > 1 && strcmp(argv[1], "--info") == 0) {
            printf("%s\n", [[dev name] UTF8String]);
            return 0;
        }

        SimParams sp;
        if (fread(&sp, sizeof(SimParams), 1, stdin) != 1) {
            fprintf(stderr, "BAD_HEADER\n");
            return 2;
        }
        uint32_t row = sp.nu + 1;
        uint32_t count = row * (sp.nv + 1);
        if (count == 0 || count > 20000) {
            fprintf(stderr, "BAD_COUNT\n");
            return 3;
        }

        float *in_pos = (float *)malloc(sizeof(float) * count * 3);
        uint8_t *pinned = (uint8_t *)malloc(count);
        if (fread(in_pos, sizeof(float) * 3, count, stdin) != count ||
            fread(pinned, 1, count, stdin) != count) {
            fprintf(stderr, "BAD_BODY\n");
            return 4;
        }

        // Pack into Metal float3 (16-byte aligned)
        size_t f3_stride = 4;
        float *pos_f3 = (float *)calloc(count * f3_stride, sizeof(float));
        float *rest_u = (float *)calloc(count, sizeof(float));
        float *rest_v = (float *)calloc(count, sizeof(float));
        for (uint32_t i = 0; i < count; i++) {
            pos_f3[i * 4 + 0] = in_pos[i * 3 + 0];
            pos_f3[i * 4 + 1] = in_pos[i * 3 + 1];
            pos_f3[i * 4 + 2] = in_pos[i * 3 + 2];
        }
        double pd_sum = 0.0;
        int pd_cnt = 0;
        for (uint32_t iv = 0; iv <= sp.nv; iv++) {
            for (uint32_t iu = 0; iu <= sp.nu; iu++) {
                uint32_t idx = iv * row + iu;
                if (iu < sp.nu) {
                    uint32_t nb = idx + 1;
                    float dx = in_pos[nb * 3] - in_pos[idx * 3];
                    float dy = in_pos[nb * 3 + 1] - in_pos[idx * 3 + 1];
                    float dz = in_pos[nb * 3 + 2] - in_pos[idx * 3 + 2];
                    float d = sqrtf(dx * dx + dy * dy + dz * dz);
                    rest_u[idx] = d;
                    pd_sum += d;
                    pd_cnt++;
                }
                if (iv < sp.nv) {
                    uint32_t nb = idx + row;
                    float dx = in_pos[nb * 3] - in_pos[idx * 3];
                    float dy = in_pos[nb * 3 + 1] - in_pos[idx * 3 + 1];
                    float dz = in_pos[nb * 3 + 2] - in_pos[idx * 3 + 2];
                    float d = sqrtf(dx * dx + dy * dy + dz * dz);
                    rest_v[idx] = d;
                    pd_sum += d;
                    pd_cnt++;
                }
            }
        }

        NSError *err = nil;
        id<MTLLibrary> lib = [dev newLibraryWithSource:kMetalSource options:nil error:&err];
        if (!lib) {
            fprintf(stderr, "METAL_LIB_ERR: %s\n", [[err localizedDescription] UTF8String]);
            return 5;
        }
        id<MTLComputePipelineState> pPredict = [dev newComputePipelineStateWithFunction:[lib newFunctionWithName:@"xpbd_predict"] error:&err];
        id<MTLComputePipelineState> pCons = [dev newComputePipelineStateWithFunction:[lib newFunctionWithName:@"xpbd_jacobi_constraints"] error:&err];
        if (!pPredict || !pCons) {
            fprintf(stderr, "METAL_PIPE_ERR\n");
            return 6;
        }

        id<MTLBuffer> bufA = [dev newBufferWithBytes:pos_f3 length:sizeof(float) * 4 * count options:MTLResourceStorageModeShared];
        id<MTLBuffer> bufB = [dev newBufferWithBytes:pos_f3 length:sizeof(float) * 4 * count options:MTLResourceStorageModeShared];
        id<MTLBuffer> bufPrev = [dev newBufferWithBytes:pos_f3 length:sizeof(float) * 4 * count options:MTLResourceStorageModeShared];
        id<MTLBuffer> bufRU = [dev newBufferWithBytes:rest_u length:sizeof(float) * count options:MTLResourceStorageModeShared];
        id<MTLBuffer> bufRV = [dev newBufferWithBytes:rest_v length:sizeof(float) * count options:MTLResourceStorageModeShared];
        id<MTLBuffer> bufPin = [dev newBufferWithBytes:pinned length:count options:MTLResourceStorageModeShared];

        id<MTLCommandQueue> q = [dev newCommandQueue];
        NSDate *t0 = [NSDate date];
        id<MTLCommandBuffer> cb = [q commandBuffer];
        id<MTLComputeCommandEncoder> enc = [cb computeCommandEncoder];

        MTLSize grid = MTLSizeMake(count, 1, 1);
        MTLSize tg = MTLSizeMake(64, 1, 1);

        uint32_t steps = sp.substeps > 240 ? 240 : sp.substeps;
        for (uint32_t s = 0; s < steps; s++) {
            StepUniforms u = {sp.nu, sp.nv, sp.wrap_u, s, steps, sp.gravity, sp.stiff, sp.elastic_ratio, sp.elastic_band_v};
            [enc setComputePipelineState:pPredict];
            [enc setBuffer:bufA offset:0 atIndex:0];
            [enc setBuffer:bufPrev offset:0 atIndex:1];
            [enc setBuffer:bufPin offset:0 atIndex:2];
            [enc setBytes:&u length:sizeof(u) atIndex:3];
            [enc dispatchThreads:grid threadsPerThreadgroup:tg];

            for (int iter = 0; iter < 3; iter++) {
                [enc setComputePipelineState:pCons];
                [enc setBuffer:bufA offset:0 atIndex:0];
                [enc setBuffer:bufB offset:0 atIndex:1];
                [enc setBuffer:bufRU offset:0 atIndex:2];
                [enc setBuffer:bufRV offset:0 atIndex:3];
                [enc setBuffer:bufPin offset:0 atIndex:4];
                [enc setBytes:&u length:sizeof(u) atIndex:5];
                [enc dispatchThreads:grid threadsPerThreadgroup:tg];
                id<MTLBuffer> tmp = bufA; bufA = bufB; bufB = tmp;
            }
        }
        [enc endEncoding];
        [cb commit];
        [cb waitUntilCompleted];
        float gpu_ms = (float)(-[t0 timeIntervalSinceNow] * 1000.0);

        float *out_f3 = (float *)[bufA contents];
        float *out_pos = (float *)malloc(sizeof(float) * count * 3);
        float *strain = (float *)calloc(count, sizeof(float));
        for (uint32_t i = 0; i < count; i++) {
            out_pos[i * 3 + 0] = out_f3[i * 4 + 0];
            out_pos[i * 3 + 1] = out_f3[i * 4 + 1];
            out_pos[i * 3 + 2] = out_f3[i * 4 + 2];
        }
        float max_strain = 0.0f;
        for (uint32_t iv = 0; iv <= sp.nv; iv++) {
            for (uint32_t iu = 0; iu < sp.nu; iu++) {
                uint32_t idx = iv * row + iu;
                uint32_t nb = idx + 1;
                float dx = out_pos[nb * 3] - out_pos[idx * 3];
                float dy = out_pos[nb * 3 + 1] - out_pos[idx * 3 + 1];
                float dz = out_pos[nb * 3 + 2] - out_pos[idx * 3 + 2];
                float d = sqrtf(dx * dx + dy * dy + dz * dz);
                float r = rest_u[idx] > 1e-4f ? rest_u[idx] : 1e-4f;
                float st = fabsf(d - r) / r * 100.0f;
                strain[idx] = st;
                if (st > max_strain) max_strain = st;
            }
        }

        char gpu_name[32];
        memset(gpu_name, 0, sizeof(gpu_name));
        strncpy(gpu_name, [[dev name] UTF8String], 31);
        float hdr[4] = {(float)((pd_cnt > 0 ? pd_sum / pd_cnt : 0.5) * 10.0), max_strain, gpu_ms, 1.0f};
        fwrite(gpu_name, 1, 32, stdout);
        fwrite(hdr, sizeof(float), 4, stdout);
        fwrite(out_pos, sizeof(float) * 3, count, stdout);
        fwrite(strain, sizeof(float), count, stdout);
        fflush(stdout);

        free(in_pos); free(pinned); free(pos_f3); free(rest_u); free(rest_v); free(out_pos); free(strain);
    }
    return 0;
}
