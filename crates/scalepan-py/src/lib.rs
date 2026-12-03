#![forbid(unsafe_code)]
#![warn(missing_docs)]
//! Thin PyO3 wrapper over the scalepan core primitives.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use scalepan::ScalepanError;

fn err(e: ScalepanError) -> PyErr {
    PyValueError::new_err(e.to_string())
}

#[pyfunction]
fn u01(seed: u64) -> f64 {
    scalepan::u01(seed)
}

#[pyfunction]
fn mean(xs: Vec<f64>) -> PyResult<f64> {
    scalepan::mean(&xs).map_err(err)
}

#[pyfunction]
fn median(xs: Vec<f64>) -> PyResult<f64> {
    scalepan::median(&xs).map_err(err)
}

#[pyfunction]
fn iqr(xs: Vec<f64>) -> PyResult<f64> {
    scalepan::iqr(&xs).map_err(err)
}

#[pyfunction]
fn brier_loss(p: Vec<f64>, y: Vec<f64>) -> PyResult<f64> {
    scalepan::brier_loss(&p, &y).map_err(err)
}

#[pyfunction]
fn log_loss(p: Vec<f64>, y: Vec<f64>, eps: f64) -> PyResult<f64> {
    scalepan::log_loss(&p, &y, eps).map_err(err)
}

#[pyfunction]
fn expected_calibration_error(p: Vec<f64>, y: Vec<f64>, bins: usize) -> PyResult<f64> {
    scalepan::expected_calibration_error(&p, &y, bins).map_err(err)
}

#[pyfunction]
fn exact_shapley(values: Vec<f64>, n: usize) -> PyResult<Vec<f64>> {
    scalepan::exact_shapley(&values, n).map_err(err)
}

#[pymodule]
fn _scalepan(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(u01, m)?)?;
    m.add_function(wrap_pyfunction!(mean, m)?)?;
    m.add_function(wrap_pyfunction!(median, m)?)?;
    m.add_function(wrap_pyfunction!(iqr, m)?)?;
    m.add_function(wrap_pyfunction!(brier_loss, m)?)?;
    m.add_function(wrap_pyfunction!(log_loss, m)?)?;
    m.add_function(wrap_pyfunction!(expected_calibration_error, m)?)?;
    m.add_function(wrap_pyfunction!(exact_shapley, m)?)?;
    Ok(())
}
