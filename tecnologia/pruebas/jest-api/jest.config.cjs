// Jest + Supertest: reglas de negocio del SGA probadas por HTTP contra el sistema levantado
// (Sprint 2, actividad 7; constitución v1.5.0, principio VI: complemento de pytest, como Postman).
// La lógica de la API (Python) la mide pytest-cov; aquí la cobertura es la de la biblioteca de
// apoyo de las pruebas (apoyo/), y los resultados quedan en un reporte JUnit.
const path = require('node:path');

const SALIDA = path.resolve(__dirname, '../../../evidencias/EQ-07/jest-api');

/** @type {import('jest').Config} */
module.exports = {
  preset: 'ts-jest',
  testEnvironment: 'node',
  roots: ['<rootDir>/pruebas'],
  testTimeout: 30000,
  collectCoverageFrom: ['apoyo/**/*.ts'],
  coverageDirectory: path.join(SALIDA, 'cobertura'),
  coverageReporters: ['text', 'text-summary', 'html', 'lcov'],
  reporters: [
    'default',
    [
      'jest-junit',
      {
        outputDirectory: SALIDA,
        outputName: 'resultados-junit.xml',
        suiteName: 'SGA - reglas de negocio por la API (Jest + Supertest)',
        classNameTemplate: '{classname}',
        titleTemplate: '{title}',
      },
    ],
  ],
};
